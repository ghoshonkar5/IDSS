"""
Ingests the Sales Projection xlsx into the analogues/enquiries tables.
Run: python scripts/ingest_xlsx.py --file path/to/file.xlsx --write-db
"""
import pandas as pd
import json
import uuid
import os
import sys
from datetime import date, datetime
from typing import Optional

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from dotenv import load_dotenv
load_dotenv()

from data.models import get_engine, get_session_factory, Analogue, DataQualityFlag


COLUMN_MAP = {
    "A": "enquiry_id",
    "B": "enquiry_date",
    "C": "client_name",
    "D": "project_description",
    "E": "product_category",
    "F": "region",
    "G": "sales_stage",
    "H": "channel",
    "I": "quoted_value",
    "J": "quote_date",
    "K": "expected_decision_date",
    "L": "probability_tier",
    "M": "win_probability_pct",
    "N": "total_sales_value_overall",
    "O": "currency_overall",
    "P": "total_sales_value_india",
    "Q": "currency_india",
    "R": "fx_rate_overall",
    "S": "india_share_pct",
    "T": "fx_rate_india",
}

VALID_CURRENCIES = {"CNY", "EUR", "GBP", "INR", "USD"}


def safe_date(val) -> Optional[date]:
    if pd.isna(val):
        return None
    if isinstance(val, (datetime, pd.Timestamp)):
        return val.date()
    try:
        return pd.to_datetime(val).date()
    except Exception:
        return None


def safe_float(val) -> Optional[float]:
    try:
        return float(val) if not pd.isna(val) else None
    except Exception:
        return None


def validate_and_flag(row: dict, enquiry_id: str) -> list:
    flags = []

    if not row.get("quote_date"):
        flags.append(("missing_quote_date", "quote_date is null"))
    if not row.get("expected_decision_date"):
        flags.append(("missing_decision_date", "expected_decision_date is null"))

    fx_overall = row.get("fx_rate_overall") or 0
    fx_india   = row.get("fx_rate_india") or 0
    if fx_overall == 0:
        flags.append(("fx_rate_zero", "fx_rate_overall is 0 or null"))
    if fx_india == 0:
        flags.append(("fx_rate_zero", "fx_rate_india is 0 or null"))

    qv = row.get("quoted_value") or 0
    if qv < 0:
        flags.append(("negative_quoted_value", f"quoted_value={qv}"))

    wp = row.get("win_probability_pct")
    if wp is not None and (wp < 0 or wp > 100):
        flags.append(("win_prob_out_of_range", f"win_probability_pct={wp}"))

    overall_inr = row.get("total_sales_value_overall_inr") or 0
    india_inr   = row.get("total_sales_value_india_inr") or 0
    stored_share = row.get("india_share_pct") or 0

    if overall_inr > 0:
        computed_share = (india_inr / overall_inr) * 100
        if abs(computed_share - stored_share) > 1.0:
            flags.append(("india_share_mismatch",
                f"computed={computed_share:.2f}% stored={stored_share:.2f}%"))

    return flags


def ingest(filepath: str, write_db: bool = False, version: str = "v1"):
    df = pd.read_excel(filepath, header=0)
    print(f"Loaded {len(df)} rows from {filepath}")

    db_path   = os.getenv("DB_PATH", "data/idss.db")
    engine    = get_engine(db_path)
    db        = get_session_factory(engine)()

    inserted = skipped = flagged = 0

    for idx, raw_row in df.iterrows():
        cols = list(df.columns)
        row  = {}

        for letter, field in COLUMN_MAP.items():
            col_idx = ord(letter) - ord("A")
            if col_idx < len(cols):
                row[field] = raw_row.iloc[col_idx]
            else:
                row[field] = None

        enquiry_id = str(row.get("enquiry_id") or f"ENQ-IMP-{idx+1:04d}")

        fx_overall = safe_float(row.get("fx_rate_overall")) or 1.0
        fx_india   = safe_float(row.get("fx_rate_india"))   or 1.0
        tsv_overall = safe_float(row.get("total_sales_value_overall")) or 0
        tsv_india   = safe_float(row.get("total_sales_value_india"))   or 0

        row["total_sales_value_overall_inr"] = tsv_overall * fx_overall
        row["total_sales_value_india_inr"]   = tsv_india   * fx_india
        row["fx_snapshot_date"]              = date.today()

        flags = validate_and_flag(row, enquiry_id)
        if flags:
            flagged += 1

        if write_db:
            existing = db.query(Analogue).filter(Analogue.enquiry_id == enquiry_id).first()
            if existing:
                skipped += 1
                continue

            analogue = Analogue(
                enquiry_id                    = enquiry_id,
                enquiry_date                  = safe_date(row.get("enquiry_date")),
                client_name                   = str(row.get("client_name") or ""),
                project_description           = str(row.get("project_description") or ""),
                product_category              = str(row.get("product_category") or ""),
                region                        = str(row.get("region") or ""),
                sales_stage                   = str(row.get("sales_stage") or ""),
                channel                       = str(row.get("channel") or ""),
                quoted_value                  = safe_float(row.get("quoted_value")) or 0,
                quote_date                    = safe_date(row.get("quote_date")),
                expected_decision_date        = safe_date(row.get("expected_decision_date")),
                probability_tier              = str(row.get("probability_tier") or "Medium"),
                win_probability_pct           = safe_float(row.get("win_probability_pct")) or 50,
                total_sales_value_overall     = tsv_overall,
                currency_overall              = str(row.get("currency_overall") or "INR"),
                total_sales_value_india       = tsv_india,
                currency_india                = str(row.get("currency_india") or "INR"),
                fx_rate_overall               = fx_overall,
                india_share_pct               = safe_float(row.get("india_share_pct")) or 0,
                fx_rate_india                 = fx_india,
                total_sales_value_overall_inr = row["total_sales_value_overall_inr"],
                total_sales_value_india_inr   = row["total_sales_value_india_inr"],
                fx_snapshot_date              = row["fx_snapshot_date"],
            )
            db.add(analogue)

            for flag_type, flag_detail in flags:
                flag = DataQualityFlag(
                    flag_id    = f"FLG-{uuid.uuid4().hex[:8].upper()}",
                    enquiry_id = enquiry_id,
                    flag_type  = flag_type,
                    flag_detail = flag_detail,
                )
                db.add(flag)

            inserted += 1

    if write_db:
        db.commit()

    db.close()
    print(f"\nIngestion complete: {inserted} inserted, {skipped} skipped, {flagged} flagged")