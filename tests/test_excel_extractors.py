from pathlib import Path

import openpyxl

from gpdd_os.excel_extractors import (
    _row_values,
    extract_workbook_summary,
    _find_candidate_sheets,
    _detect_header_row,
    FUND_SHEET_KEYWORDS,
    PROJECT_SHEET_KEYWORDS,
)


def test_row_values_preserves_middle_empty_cells():
    assert _row_values(("项目名称", None, "最新账面价值")) == ["项目名称", "", "最新账面价值"]


def test_extract_workbook_summary_reads_sheet_names_and_preview(tmp_path):
    path = tmp_path / "数据依据.xlsx"
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "在管基金业绩"
    ws.append(["基金名称", "基金规模", "已投金额"])
    ws.append(["测试基金", 10000, 8000])
    ws2 = wb.create_sheet("投资项目业绩")
    ws2.append(["项目名称", "投资金额", "最新账面价值"])
    ws2.append(["测试项目", -1000, 1500])
    wb.save(path)

    summary = extract_workbook_summary(path)

    assert summary["文件名"] == "数据依据.xlsx"
    assert summary["工作表"] == ["在管基金业绩", "投资项目业绩"]
    assert summary["预览"]["在管基金业绩"][0] == ["基金名称", "基金规模", "已投金额"]
    assert summary["预览"]["投资项目业绩"][1] == ["测试项目", -1000, 1500]


def test_fuzzy_sheet_name_matching():
    """Test that sheets with alternative names are found."""

    class FakeSheet:
        def __init__(self, title):
            self.title = title

    class FakeWorkbook:
        def __init__(self, titles):
            self.worksheets = [FakeSheet(t) for t in titles]

    # Test fund sheet matching with alternative name
    wb = FakeWorkbook(["Sheet1", "基金业绩汇总", "项目明细"])
    result = _find_candidate_sheets(wb, FUND_SHEET_KEYWORDS)
    assert len(result) == 1
    assert result[0].title == "基金业绩汇总"

    # Test fund sheet matching with English keywords
    wb2 = FakeWorkbook(["Fund Performance Summary", "Other"])
    result2 = _find_candidate_sheets(wb2, FUND_SHEET_KEYWORDS)
    assert len(result2) == 1
    assert result2[0].title == "Fund Performance Summary"

    # Test project sheet matching
    wb3 = FakeWorkbook(["数据表", "投资项目业绩", "其他"])
    result3 = _find_candidate_sheets(wb3, PROJECT_SHEET_KEYWORDS)
    assert len(result3) == 1
    assert result3[0].title == "投资项目业绩"


def test_header_row_detection():
    """Test that the correct header row is detected even if not first."""

    class FakeSheet:
        def __init__(self, rows_data):
            self.rows_data = rows_data

        def iter_rows(self, max_row=15, values_only=True):
            for row in self.rows_data[:max_row]:
                yield tuple(row)

    # Create a fake sheet with junk rows before the header
    sheet = FakeSheet([
        ["Junk", "Data", "Here"],
        ["More", "Junk"],
        ["基金名称", "基金规模", "已投金额"],  # Header row at index 2
        ["测试基金", 10000, 8000],
    ])

    target_cols = ["基金名称", "基金规模", "已投金额"]
    result = _detect_header_row(sheet, target_cols)

    assert result is not None
    row_idx, headers = result
    assert row_idx == 2  # Found at index 2
    assert "基金名称" in headers
    assert "基金规模" in headers
    assert "已投金额" in headers
