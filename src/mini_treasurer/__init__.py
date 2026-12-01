"""Mini Treasurer — small, auditable idle-cash management.

Work out how much cash is actually idle, rank the places it could go
by after-tax yield, and split it so some stays liquid and the rest is
laddered across maturities. Built for fractional CFOs and founders
whose cash sits in a checking account earning almost nothing.

No API keys, no network calls, no black box. Every number can be
traced back to its inputs, and the tool never fetches rates — it ranks
the rate sheet you give it, because a stale yield is worse than no
yield at all. Every draft summary is marked for human review before
any money moves.
"""

from .commentary import draft_treasury_commentary
from .treasurer import after_tax_yield, check_cash, plan_cash, rank_options

__all__ = [
    "after_tax_yield",
    "check_cash",
    "draft_treasury_commentary",
    "plan_cash",
    "rank_options",
]

__version__ = "0.1.0"
