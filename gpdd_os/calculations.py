from __future__ import annotations

from datetime import date


def _safe_divide(numerator: float, denominator: float) -> float | None:
    if denominator == 0:
        return None
    return numerator / denominator


def calculate_moc(invested_amount: float, distributed_amount: float, nav: float) -> float | None:
    return _safe_divide(distributed_amount + nav, invested_amount)


def calculate_dpi(paid_in_capital: float, distributed_amount: float) -> float | None:
    return _safe_divide(distributed_amount, paid_in_capital)


def calculate_tvpi(paid_in_capital: float, distributed_amount: float, nav: float) -> float | None:
    return _safe_divide(distributed_amount + nav, paid_in_capital)


def _npv(rate: float, cashflows: list[tuple[date, float]]) -> float:
    start = cashflows[0][0]
    total = 0.0
    for cashflow_date, amount in cashflows:
        years = (cashflow_date - start).days / 365.0
        total += amount / ((1 + rate) ** years)
    return total


def calculate_xirr(cashflows: list[tuple[date, float]], guess: float = 0.1) -> float:
    if len(cashflows) < 2:
        raise ValueError("XIRR 至少需要两笔现金流")
    if not any(amount < 0 for _, amount in cashflows) or not any(amount > 0 for _, amount in cashflows):
        raise ValueError("XIRR 需要同时包含流入和流出")

    rate = guess
    for _ in range(100):
        value = _npv(rate, cashflows)
        derivative = (_npv(rate + 1e-6, cashflows) - value) / 1e-6
        if derivative == 0:
            break
        next_rate = rate - value / derivative
        if abs(next_rate - rate) < 1e-8:
            return next_rate
        rate = next_rate
    return rate


def calculate_management_fee(
    base_amount: float,
    annual_rate: float,
    period_days: int = 365,
    fee_basis: str = "committed",  # "committed" or "paid_in" or "invested" or "nav"
) -> float | None:
    """Calculate management fee for a period.

    Args:
        base_amount: The amount on which the fee is calculated (committed capital, paid-in, etc.)
        annual_rate: Annual management fee rate (e.g., 0.02 for 2%)
        period_days: Number of days in the fee period (365 for annual, ~90 for quarterly)
        fee_basis: Description of the fee basis for documentation

    Returns:
        The management fee amount, or None if inputs are invalid.
    """
    if base_amount is None or base_amount <= 0:
        return None
    if annual_rate is None or annual_rate < 0:
        return None
    daily_rate = annual_rate / 365
    return base_amount * daily_rate * period_days


def calculate_management_fee_schedule(
    committed_capital: float,
    paid_in_capital: float,
    annual_rate: float,
    investment_period_years: int = 3,
    total_fund_years: int = 7,
    fee_basis_investment: str = "committed",
    fee_basis_post_investment: str = "paid_in",
    rate_step_down: float = 0.0,
) -> list[dict]:
    """Generate a yearly management fee schedule for a fund's lifecycle.

    During investment period: fee based on committed capital (or as specified).
    Post investment period: fee based on paid-in capital (or as specified), with optional rate step-down.

    Returns list of dicts with year, basis, rate, fee_amount.
    """
    schedule = []

    for year in range(1, total_fund_years + 1):
        if year <= investment_period_years:
            basis = committed_capital if fee_basis_investment == "committed" else paid_in_capital
            rate = annual_rate
            basis_label = fee_basis_investment
        else:
            basis = paid_in_capital if fee_basis_post_investment == "paid_in" else committed_capital
            rate = max(annual_rate - rate_step_down * (year - investment_period_years), 0)
            basis_label = fee_basis_post_investment

        fee = calculate_management_fee(basis, rate)
        schedule.append({
            "year": year,
            "basis_type": basis_label,
            "basis_amount": basis,
            "rate": rate,
            "fee_amount": fee or 0.0,
            "is_investment_period": year <= investment_period_years,
        })

    return schedule


def verify_management_fee(
    reported_fee: float,
    base_amount: float,
    annual_rate: float,
    period_days: int = 365,
    tolerance_pct: float = 5.0,
) -> dict:
    """Compare reported management fee against calculated fee.

    Returns a dict with calculated_fee, difference, difference_pct, and within_tolerance.
    """
    calculated = calculate_management_fee(base_amount, annual_rate, period_days)
    if calculated is None:
        return {
            "calculated_fee": None,
            "reported_fee": reported_fee,
            "difference": None,
            "difference_pct": None,
            "within_tolerance": False,
            "note": "无法计算管理费（基础金额或费率无效）",
        }

    diff = reported_fee - calculated
    diff_pct = (diff / calculated * 100) if calculated > 0 else 0.0

    return {
        "calculated_fee": round(calculated, 2),
        "reported_fee": round(reported_fee, 2),
        "difference": round(diff, 2),
        "difference_pct": round(diff_pct, 2),
        "within_tolerance": abs(diff_pct) <= tolerance_pct,
        "note": "差异在容差范围内" if abs(diff_pct) <= tolerance_pct else f"差异 {diff_pct:.1f}% 超出 {tolerance_pct}% 容差",
    }
