"""Deterministic draft commentary for a cash plan.

The text only repeats numbers the treasurer actually produced. It
never invents a reason rates moved or a bank changed its offer, and
it is always marked for human review before any money moves — a yield
is only real once it is checked on the day.
"""

from __future__ import annotations

from .treasurer import check_cash


def draft_treasury_commentary(plan: dict, monthly_burn: float) -> str:
    """Write a first-draft, one-paragraph summary of the cash plan."""
    check = check_cash(plan, monthly_burn)
    lines = [
        f"Draft cash summary: ${plan['total_cash']:,.0f} on hand, "
        f"${plan['reserve']:,.0f} held as reserve "
        f"(${plan['reserve_buffer']:,.0f} operating buffer plus "
        f"${plan['due_within_90_days']:,.0f} due in the next 90 days), "
        f"leaving ${plan['idle_cash']:,.0f} idle.",
    ]
    if plan["allocations"]:
        lines.append(
            "Plan: " + "; ".join(
                f"${a['amount']:,.0f} in {a['name']} "
                f"({a['after_tax_yield_pct']}% after tax)"
                for a in plan["allocations"]) + ".")
        lines.append(
            f"Expected income about ${check['expected_annual_income']:,.0f} "
            f"a year after tax ({check['blended_after_tax_yield_pct']}% on "
            f"the idle cash), about "
            f"${check['extra_annual_income']:,.0f} more than leaving it "
            f"in a 0.5% checking account.")
    if check["warnings"]:
        lines.append("Flags: " + " ".join(check["warnings"]))
    lines.append("Human review required before moving money — "
                 "re-check every yield on the day, and confirm each "
                 "minimum and early-withdrawal rule.")
    return " ".join(lines)
