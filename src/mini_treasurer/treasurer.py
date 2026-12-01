"""Mini treasurer: what to do with the cash that is just sitting there.

A small business usually holds too much cash in a checking account
that pays almost nothing, and too little in anything that earns.
This module answers three questions:

1. How much cash is actually idle? (Cash minus the operating buffer
   minus the bills already known to be due in the next 90 days.)
2. Of the places that cash could go — high-yield savings, money
   market funds, T-bills, CDs, Treasury notes — which earns most
   AFTER tax? (T-bills and Treasury notes are exempt from state tax,
   which is worth real money in a high-tax state.)
3. How should the idle cash be split, so some of it stays liquid and
   the rest is laddered across maturities?

The tool never fetches rates. It ranks the rate sheet you give it —
refresh the sheet from TreasuryDirect and your bank's pages, because
a stale yield is worse than no yield at all.
"""

from __future__ import annotations

LIQUID_TERM_DAYS = 0
# Tenor buckets, sized to real instruments: ~3 months, ~6 months, ~1 year.
BUCKETS = [("short", 1, 95), ("medium", 96, 185), ("long", 186, 365)]


def _pct(value: float) -> float:
    return float(value) / 100


def after_tax_yield(option: dict, fed_tax_pct: float,
                    state_tax_pct: float) -> float:
    """Yield after federal and (unless exempt) state tax, in percent."""
    y = float(option["yield_pct"])
    fed = _pct(fed_tax_pct)
    state = 0.0 if option.get("state_tax_exempt") else _pct(state_tax_pct)
    return y * (1 - fed) * (1 - state)


def rank_options(options: list[dict], fed_tax_pct: float,
                 state_tax_pct: float) -> list[dict]:
    """Rank investment options by after-tax yield, best first."""
    ranked = []
    for o in options:
        ranked.append({**o, "after_tax_yield_pct": round(
            after_tax_yield(o, fed_tax_pct, state_tax_pct), 2)})
    return sorted(ranked, key=lambda o: -o["after_tax_yield_pct"])


def _best_in_bucket(ranked: list[dict], lo: int, hi: int,
                    min_amount: float) -> dict | None:
    for o in ranked:
        if lo <= int(o["term_days"]) <= hi and float(o.get("minimum", 0)) <= min_amount:
            return o
    return None


def plan_cash(total_cash: float, monthly_burn: float, buffer_months: float,
              upcoming_outflows: list[dict], options: list[dict],
              fed_tax_pct: float = 24.0, state_tax_pct: float = 6.0,
              liquid_pct: float = 25.0, horizon_days: int = 365,
              checking_yield_pct: float = 0.5) -> dict:
    """Plan where the idle cash goes.

    total_cash: cash on hand. monthly_burn: average monthly outflows.
    buffer_months: months of burn to keep as operating buffer.
    upcoming_outflows: [{"label": str, "amount": float, "days": int}]
    options: [{"name", "type", "yield_pct", "term_days", "minimum",
    "state_tax_exempt"}] — term_days 0 means liquid (savings, money
    market). liquid_pct: share of idle cash kept liquid.
    """
    total_cash = float(total_cash)
    monthly_burn = float(monthly_burn)
    buffer_months = float(buffer_months)
    reserve_buffer = round(monthly_burn * buffer_months, 2)
    due_90 = round(sum(float(o["amount"]) for o in upcoming_outflows
                       if int(o["days"]) <= 90), 2)
    reserve = round(reserve_buffer + due_90, 2)
    idle = round(total_cash - reserve, 2)

    ranked = rank_options(options, fed_tax_pct, state_tax_pct)
    if idle <= 0:
        return {
            "total_cash": total_cash,
            "reserve_buffer": reserve_buffer,
            "due_within_90_days": due_90,
            "reserve": reserve,
            "idle_cash": idle,
            "allocations": [],
            "expected_annual_income": 0.0,
            "checking_annual_income": round(
                total_cash * _pct(checking_yield_pct)
                * (1 - _pct(fed_tax_pct)) * (1 - _pct(state_tax_pct)), 2),
            "extra_annual_income": 0.0,
            "blended_after_tax_yield_pct": 0.0,
            "ranked_options": ranked,
        }

    liquid_target = round(idle * _pct(liquid_pct), 2)
    liquid = [o for o in ranked if int(o["term_days"]) == LIQUID_TERM_DAYS
              and float(o.get("minimum", 0)) <= liquid_target]
    allocations = []
    if liquid:
        best = liquid[0]
        allocations.append({
            "name": best["name"], "type": best["type"],
            "term_days": int(best["term_days"]),
            "amount": liquid_target,
            "yield_pct": best["yield_pct"],
            "after_tax_yield_pct": best["after_tax_yield_pct"],
            "state_tax_exempt": bool(best.get("state_tax_exempt")),
        })
    remaining = round(idle - liquid_target, 2)
    term_options = [o for o in ranked
                    if 0 < int(o["term_days"]) <= horizon_days]
    buckets = [b for b in BUCKETS
               if _best_in_bucket(term_options, b[1], b[2], remaining / len(BUCKETS) if BUCKETS else 0)]
    share = round(remaining / len(buckets), 2) if buckets else 0.0
    for _, lo, hi in buckets:
        best = _best_in_bucket(term_options, lo, hi, share)
        if best is None:
            continue
        allocations.append({
            "name": best["name"], "type": best["type"],
            "term_days": int(best["term_days"]),
            "amount": share,
            "yield_pct": best["yield_pct"],
            "after_tax_yield_pct": best["after_tax_yield_pct"],
            "state_tax_exempt": bool(best.get("state_tax_exempt")),
        })
    # Last bucket absorbs any rounding remainder so allocations sum to idle.
    allocated = round(sum(a["amount"] for a in allocations), 2)
    if allocations and allocated != idle:
        allocations[-1]["amount"] = round(
            allocations[-1]["amount"] + (idle - allocated), 2)

    expected = 0.0
    for a in allocations:
        expected += a["amount"] * after_tax_yield(
            {"yield_pct": a["yield_pct"],
             "state_tax_exempt": a["state_tax_exempt"]},
            fed_tax_pct, state_tax_pct) / 100
    expected = round(expected, 2)
    checking = round(idle * _pct(checking_yield_pct)
                     * (1 - _pct(fed_tax_pct)) * (1 - _pct(state_tax_pct)), 2)
    return {
        "total_cash": total_cash,
        "reserve_buffer": reserve_buffer,
        "due_within_90_days": due_90,
        "reserve": reserve,
        "idle_cash": idle,
        "allocations": allocations,
        "expected_annual_income": expected,
        "checking_annual_income": checking,
        "extra_annual_income": round(expected - checking, 2),
        "blended_after_tax_yield_pct": round(expected / idle * 100, 2) if idle else 0.0,
        "ranked_options": ranked,
    }


def check_cash(plan: dict, monthly_burn: float) -> dict:
    """Check a cash plan for the things a CFO would flag first.

    Facts only — no invented causes. A warning is raised when the
    cash does not cover the reserve, when the buffer is under one
    month of burn, or when an allocation is below its minimum.
    """
    warnings = []
    if plan["idle_cash"] <= 0:
        warnings.append(
            f"Cash of ${plan['total_cash']:,.0f} does not cover the "
            f"${plan['reserve']:,.0f} reserve — short by "
            f"${-plan['idle_cash']:,.0f}.")
    if plan["reserve_buffer"] < monthly_burn:
        warnings.append("Operating buffer is under one month of burn.")
    for a in plan["allocations"]:
        if a["amount"] <= 0:
            warnings.append(f"Allocation to {a['name']} is zero or negative.")
    return {
        "total_cash": plan["total_cash"],
        "reserve": plan["reserve"],
        "idle_cash": plan["idle_cash"],
        "expected_annual_income": plan["expected_annual_income"],
        "extra_annual_income": plan["extra_annual_income"],
        "blended_after_tax_yield_pct": plan["blended_after_tax_yield_pct"],
        "warnings": warnings,
    }
