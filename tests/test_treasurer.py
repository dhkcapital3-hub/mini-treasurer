"""Tests for mini-treasurer v0.1.0."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from mini_treasurer import (
    after_tax_yield,
    check_cash,
    draft_treasury_commentary,
    plan_cash,
    rank_options,
)
from mini_treasurer.cli import (
    EXAMPLE_BURN,
    EXAMPLE_CASH,
    EXAMPLE_BUFFER_MONTHS,
    EXAMPLE_FED_TAX,
    EXAMPLE_OUTFLOWS,
    EXAMPLE_STATE_TAX,
    _example_options,
    main,
)


def _example_plan():
    return plan_cash(EXAMPLE_CASH, EXAMPLE_BURN, EXAMPLE_BUFFER_MONTHS,
                     EXAMPLE_OUTFLOWS, _example_options(),
                     EXAMPLE_FED_TAX, EXAMPLE_STATE_TAX)


def test_example_reserve_and_idle():
    plan = _example_plan()
    assert plan["reserve_buffer"] == 105000.0
    assert plan["due_within_90_days"] == 35000.0
    assert plan["reserve"] == 140000.0
    assert plan["idle_cash"] == 110000.0


def test_after_tax_yields_state_exemption_matters():
    assert round(after_tax_yield({"yield_pct": 4.25, "state_tax_exempt": False}, 24, 6), 4) == 3.0362
    assert round(after_tax_yield({"yield_pct": 4.05, "state_tax_exempt": True}, 24, 6), 4) == 3.078
    # Same nominal yield, the Treasury beats the taxable option after tax.
    assert after_tax_yield({"yield_pct": 4.0, "state_tax_exempt": True}, 24, 6) > \
        after_tax_yield({"yield_pct": 4.0, "state_tax_exempt": False}, 24, 6)


def test_ranking_puts_jumbo_cd_first():
    ranked = rank_options(_example_options(), EXAMPLE_FED_TAX, EXAMPLE_STATE_TAX)
    assert ranked[0]["name"] == "Jumbo 6-month CD"
    assert ranked[0]["after_tax_yield_pct"] == 3.29
    assert ranked[1]["name"] == "6-month CD"
    assert ranked[1]["after_tax_yield_pct"] == 3.14


def test_allocation_splits_idle_four_ways_and_sums_to_idle():
    plan = _example_plan()
    amounts = {a["name"]: a["amount"] for a in plan["allocations"]}
    assert amounts == {
        "Money market fund": 27500.0,
        "3-month T-bill": 27500.0,
        "6-month CD": 27500.0,
        "1-year Treasury note": 27500.0,
    }
    assert round(sum(amounts.values()), 2) == 110000.0


def test_jumbo_cd_skipped_for_its_minimum():
    plan = _example_plan()
    names = [a["name"] for a in plan["allocations"]]
    assert "Jumbo 6-month CD" not in names
    assert "6-month CD" in names


def test_expected_income_and_extra_vs_checking():
    plan = _example_plan()
    assert plan["expected_annual_income"] == 3340.03
    assert plan["checking_annual_income"] == 392.92
    assert plan["extra_annual_income"] == 2947.11
    assert plan["blended_after_tax_yield_pct"] == 3.04


def test_shortfall_when_cash_below_reserve():
    plan = plan_cash(100000, EXAMPLE_BURN, EXAMPLE_BUFFER_MONTHS,
                     EXAMPLE_OUTFLOWS, _example_options(),
                     EXAMPLE_FED_TAX, EXAMPLE_STATE_TAX)
    assert plan["idle_cash"] == -40000.0
    assert plan["allocations"] == []
    check = check_cash(plan, EXAMPLE_BURN)
    assert any("does not cover" in w for w in check["warnings"])


def test_buffer_under_one_month_is_flagged():
    plan = plan_cash(EXAMPLE_CASH, EXAMPLE_BURN, 0.5,
                     [], _example_options(),
                     EXAMPLE_FED_TAX, EXAMPLE_STATE_TAX)
    check = check_cash(plan, EXAMPLE_BURN)
    assert any("under one month" in w for w in check["warnings"])


def test_commentary_repeats_real_numbers_and_requires_human_review():
    plan = _example_plan()
    text = draft_treasury_commentary(plan, EXAMPLE_BURN)
    assert "$110,000" in text
    assert "$3,340" in text
    assert "Human review required" in text


def test_cli_example_runs():
    assert main(["--example"]) == 0
