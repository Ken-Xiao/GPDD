def test_calculate_management_fee_annual():
    from gpdd_os.calculations import calculate_management_fee
    fee = calculate_management_fee(100_000_000, 0.02)
    assert fee is not None
    assert abs(fee - 2_000_000) < 1  # 2% of 100M

def test_calculate_management_fee_quarterly():
    from gpdd_os.calculations import calculate_management_fee
    fee = calculate_management_fee(100_000_000, 0.02, period_days=91)
    assert fee is not None
    assert fee < 600_000  # ~91/365 * 2% * 100M ≈ 498,630

def test_management_fee_schedule():
    from gpdd_os.calculations import calculate_management_fee_schedule
    schedule = calculate_management_fee_schedule(
        committed_capital=500_000_000,
        paid_in_capital=400_000_000,
        annual_rate=0.02,
        investment_period_years=3,
        total_fund_years=7,
        rate_step_down=0.002,
    )
    assert len(schedule) == 7
    assert schedule[0]["basis_type"] == "committed"
    assert schedule[0]["fee_amount"] == 10_000_000  # 2% of 500M
    assert schedule[3]["basis_type"] == "paid_in"
    assert abs(schedule[3]["rate"] - 0.018) < 1e-6  # 2% - 1 * 0.2% step down
    assert abs(schedule[6]["rate"] - 0.012) < 1e-6  # 2% - 4 * 0.2% (year 7)

def test_verify_management_fee():
    from gpdd_os.calculations import verify_management_fee
    result = verify_management_fee(
        reported_fee=2_050_000,
        base_amount=100_000_000,
        annual_rate=0.02,
    )
    assert result["within_tolerance"] is True
    assert result["difference_pct"] < 5.0

def test_verify_management_fee_out_of_tolerance():
    from gpdd_os.calculations import verify_management_fee
    result = verify_management_fee(
        reported_fee=2_500_000,
        base_amount=100_000_000,
        annual_rate=0.02,
    )
    assert result["within_tolerance"] is False
