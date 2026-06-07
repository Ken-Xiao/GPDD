def test_financial_models_exist():
    from gpdd_os.models import BalanceSheetRecord, IncomeStatementRecord, CashFlowRecord
    bs = BalanceSheetRecord(entity_name="测试", period="2024-12-31", total_assets=1000.0)
    assert bs.total_assets == 1000.0

    income = IncomeStatementRecord(entity_name="测试", period="2024", revenue=500.0, net_income=100.0)
    assert income.net_income == 100.0

    cf = CashFlowRecord(entity_name="测试", period="2024", operating_cash_flow=200.0)
    assert cf.operating_cash_flow == 200.0


def test_financial_column_aliases():
    from gpdd_os.excel_extractors import FINANCIAL_COLUMN_ALIASES
    assert "总资产" in FINANCIAL_COLUMN_ALIASES
    assert "净利润" in FINANCIAL_COLUMN_ALIASES
    assert "经营活动现金流" in FINANCIAL_COLUMN_ALIASES
