# Mini Treasurer

[![Tests](https://github.com/dhkcapital3-hub/mini-treasurer/actions/workflows/tests.yml/badge.svg)](https://github.com/dhkcapital3-hub/mini-treasurer/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](pyproject.toml)

Small, auditable idle-cash management for startups and fractional CFOs.

No API keys. No network calls. No black box. Every number can be
traced back to its inputs, and every draft summary is marked
for human review before any money moves.

Built by Diana Kwon.

## Who it's for

The founder or fractional CFO whose cash sits in a checking account
earning almost nothing, while high-yield savings, money market funds,
T-bills, and CDs pay real money — and who needs to know how much of
that cash is actually free to move, and where it earns most after tax.

## What it does

- **Finds the idle cash** — cash on hand minus the operating buffer
  (months of burn) minus the bills already known to be due in the
  next 90 days.
- **Ranks options by after-tax yield** — a 4.05% T-bill can beat a
  4.25% money market fund once state tax is counted, because Treasury
  interest is exempt from state tax.
- **Ladders the idle cash** — a share stays liquid, and the rest is
  split across ~3-month, ~6-month, and ~1-year maturities, picking
  the best after-tax yield in each bucket and skipping anything whose
  minimum is above the share.
- **Shows the prize** — expected annual income after tax, and how
  much more that is than leaving the cash in a 0.5% checking account.
- **Draft treasury commentary** — deterministic first-draft text
  with the exact numbers filled in.

## A note on rates — read this first

This tool does **not** fetch live rates. The example rates are
illustrative, as of Nov 30, 2026. Yields move daily: before any
money moves, refresh your rate sheet from
[TreasuryDirect](https://www.treasurydirect.gov/) for T-bills and
notes, and from your bank's own pages for savings, money market
funds, and CDs. A stale yield is worse than no yield at all.

## Install

```bash
pip install git+https://github.com/dhkcapital3-hub/mini-treasurer.git
```

Or from source:

```bash
git clone https://github.com/dhkcapital3-hub/mini-treasurer.git
cd mini-treasurer
pip install -e ".[dev]"
```

## Quick start

```bash
python -m mini_treasurer.cli --example
```

Or with your own rate sheet (`name,type,yield_pct,term_days,minimum,state_tax_exempt`):

```bash
python -m mini_treasurer.cli --rates examples/sample_rates.csv --cash 250000 --burn 35000
```

The example, at 24% federal and 6% state tax: $250,000 on hand, a
$35,000 monthly burn, a 3-month buffer ($105,000), and a $35,000 tax
bill due in 45 days — so $140,000 stays as reserve and **$110,000 is
idle**. The plan keeps $27,500 liquid in a money market fund
(3.04% after tax) and ladders the rest: $27,500 in a 3-month T-bill
(3.08%), $27,500 in a 6-month CD (3.14%), and $27,500 in a 1-year
Treasury note (2.89%). Expected income is about **$3,340 a year
after tax** — about **$2,947 more** than leaving it in a 0.5%
checking account. The jumbo 6-month CD has the highest yield on
paper (3.29% after tax) but its $50,000 minimum is above the
$27,500 share, so the plan skips it.

In Python:

```python
from mini_treasurer import plan_cash

plan = plan_cash(
    total_cash=250000, monthly_burn=35000, buffer_months=3,
    upcoming_outflows=[{"label": "Q4 estimated tax", "amount": 35000, "days": 45}],
    options=[{"name": "Money market fund", "type": "money market",
              "yield_pct": 4.25, "term_days": 0, "minimum": 0,
              "state_tax_exempt": False}],
    fed_tax_pct=24, state_tax_pct=6,
)
print(plan["idle_cash"])  # 110000.0
```

## Tests

```bash
python -m pytest tests -q
```

Tests also run automatically on every push via GitHub Actions.

## Companion tools

[ai-cfo-toolkit](https://github.com/dhkcapital3-hub/ai-cfo-toolkit)
— the monthly close: budget vs actual variance, bear/base/bull
forecasts, cash runway, and a one-page monthly CFO pack.

[annual-budget-builder](https://github.com/dhkcapital3-hub/annual-budget-builder)
— turn last year's actuals into next year's monthly budget: growth
per line, seasonality phasing, quarterly totals, and a draft summary.

[cash-flow-forecaster](https://github.com/dhkcapital3-hub/cash-flow-forecaster)
— the 13-week cash view: weekly receipts and payments, rolling
ending cash, and the week the cash goes negative.

[accounts-receivable-tracker](https://github.com/dhkcapital3-hub/accounts-receivable-tracker)
— who owes what, how late it is, and who to call first: aging
buckets, DSO, and a ranked collections chase list.

[pricing-and-break-even-calculator](https://github.com/dhkcapital3-hub/pricing-and-break-even-calculator)
— what a price has to cover: contribution margin, break-even,
discount and cost-rise impact.

## Status

v0.1.0 — early, focused, and intentionally small. The next steps
are real-world use: try it on your real cash and your real rate
sheet, file issues for the reserve rules and ladder shapes your
business actually needs, and tell us what the treasurer is missing.

## License

MIT — see `LICENSE`.
