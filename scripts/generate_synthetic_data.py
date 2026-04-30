"""
IDSS Synthetic Data Generator
Generates 150 realistic project records into the analogues table.
All 6 statistical patterns from Section 12 are implemented.
Run: python scripts/generate_synthetic_data.py --records 150 --seed 42
"""

import argparse
import random
import json
import uuid
import sys
import os
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
from dotenv import load_dotenv
load_dotenv()

from data.models import get_engine, get_session_factory, Analogue, Enquiry
from sqlalchemy.orm import Session

# ── Vocabulary ────────────────────────────────────────────────────────────────

PRODUCT_CATEGORIES = [
    "Cat_A_Valves", "Cat_B_Flanges", "Cat_C_Pipework",
    "Cat_D_Control_Systems", "Cat_E_Electrical", "Cat_F_Instrumentation",
    "Cat_G_Structural", "Cat_H_Mechanical",
]

REGIONS = [
    "North_India", "South_India", "East_India", "West_India",
    "Middle_East", "Southeast_Asia", "Europe", "Africa",
]

SECTORS = [
    "oil_and_gas", "power", "infrastructure", "petrochemical",
    "water_treatment", "mining", "manufacturing", "defence",
]

CLIENT_TYPES = ["EPC_contractor", "Government", "Private", "OEM", "Utility"]

CHANNELS = ["Direct", "Agent", "Tender", "Framework", "Referral"]

MATERIALS = [
    "galvanised steel", "stainless steel 316L", "carbon steel",
    "duplex steel", "alloy steel", "HDPE", "cast iron", "titanium",
]

STANDARDS = ["ISO 9001", "ASME B16.5", "BIS 1239", "API 600", "IEC 61511", "ATEX"]

SALES_STAGES = ["Prospect", "Qualified", "Proposal", "Negotiation", "Closed"]

CURRENCIES = ["INR", "USD", "EUR", "GBP", "CNY"]

# ── FX rates by era (Pattern 4) ───────────────────────────────────────────────

FX_RATES_BY_YEAR = {
    2022: {"USD": 80.5,  "EUR": 88.0,  "GBP": 100.0, "CNY": 11.8, "INR": 1.0},
    2023: {"USD": 82.5,  "EUR": 90.0,  "GBP": 103.0, "CNY": 11.5, "INR": 1.0},
    2024: {"USD": 83.5,  "EUR": 91.5,  "GBP": 105.0, "CNY": 11.4, "INR": 1.0},
    2025: {"USD": 84.5,  "EUR": 93.0,  "GBP": 107.0, "CNY": 11.3, "INR": 1.0},
}


def get_fx_rate(currency: str, year: int) -> float:
    rates = FX_RATES_BY_YEAR.get(year, FX_RATES_BY_YEAR[2024])
    base = rates.get(currency, 1.0)
    return round(base + random.gauss(0, base * 0.01), 4)


# ── Project description generator ────────────────────────────────────────────

def generate_project_description(sector, client_type, material, region, qty,
                                  product_category, standard, complexity):
    complexity_words = {1: "standard", 2: "moderate", 3: "complex",
                        4: "high-complexity", 5: "highly complex"}
    templates = [
        f"Supply and install {qty} units of {material} components for {client_type} "
        f"at a {sector} site in {region}. Scope includes {complexity_words[complexity]} "
        f"engineering, procurement, and commissioning per {standard}.",

        f"Procurement and delivery of {product_category.replace('_', ' ')} equipment "
        f"for {sector} application. Client is {client_type} based in {region}. "
        f"Quantity: {qty} sets. Complexity: {complexity_words[complexity]}. "
        f"Standards: {standard}. INR billing preferred.",

        f"{client_type} requires {qty} units of {material} {product_category.replace('Cat_', '').replace('_', ' ')} "
        f"for {sector} project in {region}. {complexity_words[complexity].capitalize()} scope "
        f"with FAT, delivery, and site commissioning milestones. Compliance with {standard} mandatory.",
    ]
    return random.choice(templates)


# ── Financial field generator ─────────────────────────────────────────────────

def generate_financial_fields(complexity, sector, region, year, client_type):
    # Pattern 1 — complexity drives cost
    base_cost = 1_000_000 * complexity + random.gauss(0, 200_000)
    base_cost = max(500_000, base_cost)

    # Sector multipliers
    sector_mult = {
        "oil_and_gas": 1.4, "defence": 1.5, "petrochemical": 1.3,
        "power": 1.2, "infrastructure": 1.0, "water_treatment": 0.9,
        "mining": 1.1, "manufacturing": 1.0,
    }
    base_cost *= sector_mult.get(sector, 1.0)

    # Cost components
    materials_pct  = random.uniform(0.45, 0.60)
    labour_pct     = random.uniform(0.15, 0.25)
    logistics_pct  = random.uniform(0.08, 0.15) if region in ["Middle_East", "Europe", "Africa", "Southeast_Asia"] else random.uniform(0.04, 0.08)
    overhead_pct   = 1.0 - materials_pct - labour_pct - logistics_pct

    actual_cost_inr = round(base_cost, 2)

    # Pattern 2 — client type affects margin
    margin_params = {
        "Government":     (0.10, 0.03),
        "EPC_contractor": (0.15, 0.04),
        "Private":        (0.18, 0.06),
        "OEM":            (0.14, 0.04),
        "Utility":        (0.12, 0.03),
    }
    mean_m, std_m = margin_params.get(client_type, (0.14, 0.04))
    actual_margin_pct = round(random.gauss(mean_m * 100, std_m * 100), 2)

    quoted_value = round(actual_cost_inr * (1 + actual_margin_pct / 100) * random.uniform(0.95, 1.1), 2)

    # Currency setup
    currency_overall = random.choice(["INR", "INR", "INR", "USD", "EUR"])
    currency_india   = "INR"
    fx_rate_overall  = get_fx_rate(currency_overall, year)
    fx_rate_india    = 1.0

    total_sales_value_overall_inr = round(quoted_value, 2)
    if currency_overall != "INR":
        total_sales_value_overall = round(quoted_value / fx_rate_overall, 2)
    else:
        total_sales_value_overall = total_sales_value_overall_inr

    # Pattern 5 — india_share_pct computed from INR values, never independent
    india_share_pct_raw = random.uniform(60, 100) if region in [
        "North_India", "South_India", "East_India", "West_India"
    ] else random.uniform(20, 60)

    total_sales_value_india_inr = round(total_sales_value_overall_inr * india_share_pct_raw / 100, 2)
    total_sales_value_india     = total_sales_value_india_inr  # INR
    india_share_pct = round((total_sales_value_india_inr / total_sales_value_overall_inr) * 100, 4)

    return {
        "actual_cost_inr":               actual_cost_inr,
        "actual_margin_pct":             actual_margin_pct,
        "quoted_value":                  quoted_value,
        "currency_overall":              currency_overall,
        "currency_india":                currency_india,
        "fx_rate_overall":               fx_rate_overall,
        "fx_rate_india":                 fx_rate_india,
        "total_sales_value_overall":     total_sales_value_overall,
        "total_sales_value_india":       total_sales_value_india,
        "total_sales_value_overall_inr": total_sales_value_overall_inr,
        "total_sales_value_india_inr":   total_sales_value_india_inr,
        "india_share_pct":               india_share_pct,
        "materials_inr":  round(actual_cost_inr * materials_pct,  2),
        "labour_inr":     round(actual_cost_inr * labour_pct,     2),
        "logistics_inr":  round(actual_cost_inr * logistics_pct,  2),
        "overhead_inr":   round(actual_cost_inr * overhead_pct,   2),
    }


# ── Milestone generator ───────────────────────────────────────────────────────

def generate_milestone_actuals(complexity, duration_days, sector):
    base = 0
    milestones = []
    names = ["PO_Award", "Engineering_Complete", "Procurement_Complete",
             "FAT", "Delivery", "Commissioning", "Project_Close"]
    pcts = [0.0, 0.10, 0.30, 0.50, 0.65, 0.85, 1.0]

    for name, pct in zip(names, pcts):
        jitter = int(random.gauss(0, duration_days * 0.03))
        day = int(duration_days * pct) + jitter
        day = max(0, min(day, duration_days))
        spend_pct = random.uniform(0.05, 0.20) if name != "PO_Award" else 0.0
        milestones.append({
            "milestone": name,
            "day_offset": day,
            "spend_pct":  round(spend_pct, 3),
        })
    return milestones


# ── Outcome assignment ────────────────────────────────────────────────────────

def assign_outcome(complexity, scope_change, win_prob, fx_risk, actual_margin_pct):
    """
    Pattern 3 — loss projects have warning signals.
    Pattern 6 — 15-20% loss rate target.
    """
    loss_score = 0
    if complexity >= 4:       loss_score += 2
    if scope_change:          loss_score += 2
    if win_prob > 75:         loss_score += 1
    if fx_risk:               loss_score += 1
    if actual_margin_pct < 8: loss_score += 1

    # Probabilistic outcome
    rand = random.random()
    if loss_score >= 4:
        # High risk — 55% loss, 15% breakeven, 30% profit
        if rand < 0.55:   return "loss"
        elif rand < 0.70: return "breakeven"
        else:             return "profit"
    elif loss_score >= 2:
        # Medium risk — 15% loss, 10% breakeven, 75% profit
        if rand < 0.15:   return "loss"
        elif rand < 0.25: return "breakeven"
        else:             return "profit"
    else:
        # Low risk — 3% loss, 5% breakeven, 92% profit
        if rand < 0.03:   return "loss"
        elif rand < 0.08: return "breakeven"
        else:             return "profit"


# ── ID generators ─────────────────────────────────────────────────────────────

def make_enquiry_id(year, seq):
    return f"ENQ-{year}-{seq:04d}"


# ── Main generator ────────────────────────────────────────────────────────────

def generate(n_records: int, seed: int, db: Session):
    random.seed(seed)
    np.random.seed(seed)

    print(f"Generating {n_records} synthetic records (seed={seed})...")

    loss_count = breakeven_count = profit_count = 0

    for i in range(n_records):
        # Pick era — spread records 2022-2025
        year = random.choice([2022, 2022, 2023, 2023, 2024, 2024, 2025])
        seq  = i + 1
        enquiry_id = make_enquiry_id(year, seq)

        # Core attributes
        complexity   = random.randint(1, 5)
        sector       = random.choice(SECTORS)
        client_type  = random.choice(CLIENT_TYPES)
        region       = random.choice(REGIONS)
        product_cat  = random.choice(PRODUCT_CATEGORIES)
        material     = random.choice(MATERIALS)
        standard     = random.choice(STANDARDS)
        channel      = random.choice(CHANNELS)
        qty          = random.choice([1, 5, 10, 25, 50, 100, 200, 500])
        scope_change = random.random() < 0.25
        fx_risk      = region in ["Middle_East", "Europe", "Africa", "Southeast_Asia"]
        win_prob     = round(random.uniform(30, 95), 1)

        # Dates
        start_day    = date(year, 1, 1) + timedelta(days=random.randint(0, 300))
        quote_date   = start_day + timedelta(days=random.randint(5, 30))
        decision_date = quote_date + timedelta(days=random.randint(14, 90))
        duration_days = random.randint(60, 540)

        # Award date logic (Section 3.4)
        has_po = random.random() < 0.45
        if has_po:
            po_date          = quote_date + timedelta(days=random.randint(10, 60))
            likely_award     = None
            probable_award   = po_date
            award_date_type  = "po_confirmed"
        else:
            po_date          = None
            likely_award     = quote_date + timedelta(days=random.randint(20, 90))
            probable_award   = likely_award
            award_date_type  = "likely"

        # Financial
        fin = generate_financial_fields(complexity, sector, region, year, client_type)

        # Outcome
        outcome = assign_outcome(
            complexity, scope_change, win_prob, fx_risk, fin["actual_margin_pct"]
        )

        # Adjust margin for loss projects
        if outcome == "loss":
            fin["actual_margin_pct"] = round(random.uniform(-15, -1), 2)
            loss_count += 1
        elif outcome == "breakeven":
            fin["actual_margin_pct"] = round(random.uniform(-1, 2), 2)
            breakeven_count += 1
        else:
            profit_count += 1

        # Sales stage — closed projects are in analogues
        sales_stage = "Closed"

        # Probability tier
        if win_prob >= 70:   prob_tier = "High"
        elif win_prob >= 40: prob_tier = "Medium"
        else:                prob_tier = "Low"

        # Description
        description = generate_project_description(
            sector, client_type, material, region, qty,
            product_cat, standard, complexity
        )

        # Milestones
        milestones = generate_milestone_actuals(complexity, duration_days, sector)

        # Build Analogue ORM object
        analogue = Analogue(
            enquiry_id                    = enquiry_id,
            enquiry_date                  = start_day,
            client_name                   = f"{client_type.replace('_', ' ')} {chr(65 + (i % 26))}",
            project_description           = description,
            product_category              = product_cat,
            region                        = region,
            sales_stage                   = sales_stage,
            channel                       = channel,
            quoted_value                  = fin["quoted_value"],
            quote_date                    = quote_date,
            expected_decision_date        = decision_date,
            probability_tier              = prob_tier,
            win_probability_pct           = win_prob,
            total_sales_value_overall     = fin["total_sales_value_overall"],
            currency_overall              = fin["currency_overall"],
            total_sales_value_india       = fin["total_sales_value_india"],
            currency_india                = fin["currency_india"],
            fx_rate_overall               = fin["fx_rate_overall"],
            india_share_pct               = fin["india_share_pct"],
            fx_rate_india                 = fin["fx_rate_india"],
            total_sales_value_overall_inr = fin["total_sales_value_overall_inr"],
            total_sales_value_india_inr   = fin["total_sales_value_india_inr"],
            fx_snapshot_date              = start_day,
            po_date                       = po_date,
            likely_award_date             = likely_award,
            probable_award_date           = probable_award,
            award_date_type               = award_date_type,
            complexity_score              = complexity,
            scope_change_flag             = scope_change,
            sector                        = sector,
            client_type                   = client_type,
            actual_cost_inr               = fin["actual_cost_inr"],
            actual_margin_pct             = fin["actual_margin_pct"],
            project_outcome               = outcome,
            project_duration_days         = duration_days,
            milestone_actuals_json        = json.dumps(milestones),
        )

        db.add(analogue)

    db.commit()

    total = loss_count + breakeven_count + profit_count
    print(f"\nDone. {total} records written to analogues table.")
    print(f"  Profit:    {profit_count:3d} ({profit_count/total*100:.1f}%)")
    print(f"  Breakeven: {breakeven_count:3d} ({breakeven_count/total*100:.1f}%)")
    print(f"  Loss:      {loss_count:3d}  ({loss_count/total*100:.1f}%)")
    print(f"\nTarget loss rate: 15-20%. Achieved: {loss_count/total*100:.1f}%")


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic IDSS training data")
    parser.add_argument("--records", type=int, default=150)
    parser.add_argument("--seed",    type=int, default=42)
    args = parser.parse_args()

    db_path = os.getenv("DB_PATH", "data/idss.db")
    engine  = get_engine(db_path)
    Session = get_session_factory(engine)
    db      = Session()

    try:
        generate(args.records, args.seed, db)
    finally:
        db.close()