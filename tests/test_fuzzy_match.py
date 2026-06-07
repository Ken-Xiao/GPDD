from gpdd_os.excel_extractors import fuzzy_match_column, COLUMN_ALIASES


def test_exact_match():
    assert fuzzy_match_column("基金名称") == "基金名称"


def test_alias_match_chinese():
    assert fuzzy_match_column("基金总规模") == "基金规模"
    assert fuzzy_match_column("实缴出资") == "实缴金额"
    assert fuzzy_match_column("被投企业") == "项目名称"


def test_alias_match_english():
    assert fuzzy_match_column("Fund Name") == "基金名称"
    assert fuzzy_match_column("Fair Value") == "最新账面价值"


def test_alias_match_case_insensitive():
    assert fuzzy_match_column("fund name") == "基金名称"
    assert fuzzy_match_column("FUND NAME") == "基金名称"


def test_fuzzy_match_close_name():
    # One character off should still match
    result = fuzzy_match_column("基金规摸")  # 摸 instead of 模
    assert result == "基金规模"


def test_no_match_returns_none():
    assert fuzzy_match_column("完全无关的列名XXXXXX") is None


def test_column_aliases_covers_key_fields():
    canonical_names = set(COLUMN_ALIASES.keys())
    assert "基金名称" in canonical_names
    assert "基金规模" in canonical_names
    assert "实缴金额" in canonical_names
    assert "已投金额" in canonical_names
    assert "已分配" in canonical_names
    assert "NAV" in canonical_names
    assert "项目名称" in canonical_names
    assert "投资金额" in canonical_names
    assert "最新账面价值" in canonical_names
