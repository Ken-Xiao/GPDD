from pathlib import Path

import openpyxl

from gpdd_os.excel_extractors import extract_fund_and_project_records


def test_extract_fund_and_project_records_from_known_sheets(tmp_path):
    path = tmp_path / "数据依据.xlsx"
    wb = openpyxl.Workbook()
    fund_sheet = wb.active
    fund_sheet.title = "在管基金业绩"
    fund_sheet.append(["基金名称", "基金规模", "实缴金额", "已投金额", "已分配", "NAV"])
    fund_sheet.append(["测试基金", 10000, 8000, 6000, 1200, 7000])
    project_sheet = wb.create_sheet("投资项目业绩")
    project_sheet.append(["在管基金", "项目名称", "投资金额", "最新账面价值"])
    project_sheet.append(["测试基金", "测试项目", -1000, 1800])
    wb.save(path)

    funds, projects = extract_fund_and_project_records(path)

    assert funds[0].fund_name == "测试基金"
    assert funds[0].committed_capital == 10000
    assert funds[0].distributed_amount == 1200
    assert projects[0].project_name == "测试项目"
    assert projects[0].latest_value == 1800
