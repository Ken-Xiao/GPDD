from datetime import date

from gpdd_os.calculations import calculate_dpi, calculate_moc, calculate_tvpi, calculate_xirr


def test_calculate_moc_dpi_tvpi():
    assert calculate_moc(invested_amount=100, distributed_amount=30, nav=120) == 1.5
    assert calculate_dpi(paid_in_capital=200, distributed_amount=50) == 0.25
    assert calculate_tvpi(paid_in_capital=200, distributed_amount=50, nav=250) == 1.5


def test_calculate_xirr_for_simple_one_year_case():
    result = calculate_xirr([
        (date(2025, 1, 1), -100.0),
        (date(2026, 1, 1), 110.0),
    ])
    assert round(result, 4) == 0.1000
