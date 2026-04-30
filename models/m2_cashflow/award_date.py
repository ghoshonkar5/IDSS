"""
M2 Cash Flow — Award Date Handler
Implements conditional logic from Section 3.4
"""

from datetime import date
from typing import Optional, Tuple


def resolve_award_date(
    po_date: Optional[date],
    likely_award_date: Optional[date],
) -> Tuple[Optional[date], str]:
    """
    Returns (probable_award_date, award_date_type).
    If po_date present: use it, type = po_confirmed
    Else: use likely_award_date, type = likely
    """
    if po_date is not None:
        return po_date, "po_confirmed"
    elif likely_award_date is not None:
        return likely_award_date, "likely"
    else:
        return None, "unresolvable"


def validate_award_date(
    po_date: Optional[date],
    likely_award_date: Optional[date],
    quote_date: Optional[date],
) -> dict:
    probable, award_type = resolve_award_date(po_date, likely_award_date)
    flags = []

    if award_type == "unresolvable":
        flags.append("award_date_unresolvable")

    if probable and quote_date and probable < quote_date:
        flags.append("award_date_before_quote")

    return {
        "probable_award_date": probable,
        "award_date_type": award_type,
        "flags": flags,
    }
