import json
import subprocess
import sys
from datetime import date

import openpyxl

from gpdd_os.cli import main


def test_scan_command_writes_inventory(tmp_path):
    data_room = tmp_path / "资料包"
    data_room.mkdir()
    (data_room / "尽调项目初步资料需求清单-0201.xlsx").write_bytes(b"sample workbook bytes")
    output = tmp_path / "outputs"

    code = main(["scan", str(data_room), "--output", str(output)])

    assert code == 0
    inventory = json.loads((output / "file_inventory.json").read_text(encoding="utf-8"))
    assert inventory[0]["file_bucket"] == "PPC与资料需求清单"
    assert (output / "ppc_match.json").exists()


def test_extract_command_writes_structured_outputs(tmp_path):
    data_room = tmp_path / "资料包"
    data_room.mkdir()
    workbook_path = data_room / "数据依据.xlsx"
    workbook = openpyxl.Workbook()
    fund_sheet = workbook.active
    fund_sheet.title = "在管基金业绩"
    fund_sheet.append(["基金名称", "基金规模", "实缴金额", "已投金额", "已分配", "NAV", "基准日"])
    fund_sheet.append(["测试基金", 10000, 8000, 7000, 3000, 6000, date(2026, 6, 6)])
    project_sheet = workbook.create_sheet("投资项目业绩")
    project_sheet.append(["在管基金", "项目名称", "投资金额", "最新账面价值"])
    project_sheet.append(["测试基金", "测试项目", 1000, 1200])
    workbook.save(workbook_path)
    output = tmp_path / "outputs"

    code = main(["extract", str(data_room), "--output", str(output)])

    assert code == 0
    assert (output / "workbook_summaries.json").exists()
    records = json.loads((output / "fund_project_records.json").read_text(encoding="utf-8"))
    assert records["funds"][0]["fund_name"] == "测试基金"
    assert records["projects"][0]["project_name"] == "测试项目"


def test_build_report_includes_initial_findings(tmp_path):
    output = tmp_path / "outputs"
    output.mkdir()
    (output / "fund_project_records.json").write_text(
        json.dumps(
            {
                "funds": [
                    {
                        "fund_name": "低DPI基金",
                        "paid_in_capital": 10000,
                        "distributed_amount": 1000,
                        "nav": 8000,
                    }
                ],
                "projects": [],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    code = main(["build-report", "--output", str(output)])

    assert code == 0
    report = (output / "report_outline.md").read_text(encoding="utf-8")
    assert "初版系统发现" in report
    assert "历史基金 DPI 偏低" in report


def test_build_report_command_writes_outline(tmp_path):
    output = tmp_path / "outputs"

    code = main(["build-report", "--output", str(output)])

    assert code == 0
    report = (output / "report_outline.md").read_text(encoding="utf-8")
    assert "# GP 尽调报告骨架" in report
    assert "## 报告摘要" in report


def test_module_execution_writes_outline(tmp_path):
    output = tmp_path / "outputs"

    completed = subprocess.run(
        [sys.executable, "-m", "gpdd_os.cli", "build-report", "--output", str(output)],
        check=False,
        capture_output=True,
        text=True,
    )

    assert completed.returncode == 0
    report = (output / "report_outline.md").read_text(encoding="utf-8")
    assert "# GP 尽调报告骨架" in report
