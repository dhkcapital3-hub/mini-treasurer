"""Command line: run the example cash plan and print the summary.

Usage:
    python -m mini_treasurer.cli --example
    python -m mini_treasurer.cli --rates examples/sample_rates.csv --cash 250000 --burn 35000
"""

from __future__ import annotations

import argparse
import csv
import json
import sys

from .commentary import draft_treasury_commentary
from .treasurer import check_cash, plan_cash

EXAMPLE_CASH = 250000
EXAMPLE_BURN = 35000
EXAMPLE_BUFFER_MONTHS = 3
EXAMPLE_OUTFLOWS = [
    {"label": "Q4 estimated tax", "amount": 35000, "days": 45},
]
EXAMPLE_FED_TAX = 24.0
EXAMPLE_STATE_TAX = 6.0


def _example_options() -> list[dict]:
    return [
        {"name": "High-yield savings", "type": "savings",
         "yield_pct": 4.10, "term_days": 0, "minimum": 0,
         "state_tax_exempt": False},
        {"name": "Money market fund", "type": "money market",
         "yield_pct": 4.25, "term_days": 0, "minimum": 0,
         "state_tax_exempt": False},
        {"name": "3-month T-bill", "type": "treasury",
         "yield_pct": 4.05, "term_days": 91, "minimum": 100,
         "state_tax_exempt": True},
        {"name": "6-month T-bill", "type": "treasury",
         "yield_pct": 3.95, "term_days": 182, "minimum": 100,
         "state_tax_exempt": True},
        {"name": "6-month CD", "type": "cd",
         "yield_pct": 4.40, "term_days": 182, "minimum": 500,
         "state_tax_exempt": False},
        {"name": "Jumbo 6-month CD", "type": "cd",
         "yield_pct": 4.60, "term_days": 182, "minimum": 50000,
         "state_tax_exempt": False},
        {"name": "1-year Treasury note", "type": "treasury",
         "yield_pct": 3.80, "term_days": 365, "minimum": 100,
         "state_tax_exempt": True},
    ]


def _print_plan(plan: dict, burn: float) -> None:
    print(f"Cash: ${plan['total_cash']:,.0f} on hand")
    print(f"Reserve: ${plan['reserve']:,.0f} "
          f"(${plan['reserve_buffer']:,.0f} buffer + "
          f"${plan['due_within_90_days']:,.0f} due in 90 days)")
    print(f"Idle cash: ${plan['idle_cash']:,.0f}")
    print("\nRanked by after-tax yield:")
    for o in plan["ranked_options"]:
        print(f"  {o['name']}: {o['yield_pct']}% nominal, "
              f"{o['after_tax_yield_pct']}% after tax"
              + (" (state-tax exempt)" if o.get("state_tax_exempt") else ""))
    print("\nPlan:")
    for a in plan["allocations"]:
        term = "liquid" if a["term_days"] == 0 else f"{a['term_days']} days"
        print(f"  ${a['amount']:,.0f} in {a['name']} ({term}, "
              f"{a['after_tax_yield_pct']}% after tax)")
    print(f"\nExpected income: ${plan['expected_annual_income']:,.0f}/year "
          f"after tax ({plan['blended_after_tax_yield_pct']}% on idle cash)")
    print(f"Extra vs 0.5% checking: ${plan['extra_annual_income']:,.0f}/year")
    print("\nChecks")
    print(json.dumps(check_cash(plan, burn), indent=2))
    print("\n" + draft_treasury_commentary(plan, burn))


def _example() -> None:
    plan = plan_cash(EXAMPLE_CASH, EXAMPLE_BURN, EXAMPLE_BUFFER_MONTHS,
                     EXAMPLE_OUTFLOWS, _example_options(),
                     EXAMPLE_FED_TAX, EXAMPLE_STATE_TAX)
    _print_plan(plan, EXAMPLE_BURN)


def _from_csv(path: str, cash: float, burn: float, buffer_months: float,
              fed_tax: float, state_tax: float) -> None:
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    options = [{
        "name": r["name"],
        "type": r["type"],
        "yield_pct": float(r["yield_pct"]),
        "term_days": int(r["term_days"]),
        "minimum": float(r.get("minimum", 0) or 0),
        "state_tax_exempt": r.get("state_tax_exempt", "").strip().lower() in ("true", "1", "yes"),
    } for r in rows]
    plan = plan_cash(cash, burn, buffer_months, [], options, fed_tax, state_tax)
    _print_plan(plan, burn)


def main(argv=None):
    p = argparse.ArgumentParser(description="Mini Treasurer")
    p.add_argument("--example", action="store_true", help="Run the built-in example")
    p.add_argument("--rates", help="Path to a rates CSV "
                   "(name,type,yield_pct,term_days,minimum,state_tax_exempt)")
    p.add_argument("--cash", type=float, default=250000, help="Cash on hand")
    p.add_argument("--burn", type=float, default=35000, help="Monthly burn")
    p.add_argument("--buffer-months", type=float, default=3,
                   help="Months of burn to keep as buffer")
    p.add_argument("--fed-tax", type=float, default=24.0, help="Federal tax rate %")
    p.add_argument("--state-tax", type=float, default=6.0, help="State tax rate %")
    args = p.parse_args(argv)
    if args.example:
        _example()
        return 0
    if args.rates:
        _from_csv(args.rates, args.cash, args.burn, args.buffer_months,
                  args.fed_tax, args.state_tax)
        return 0
    p.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
