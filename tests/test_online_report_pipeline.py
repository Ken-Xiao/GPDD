from pathlib import Path

from gpdd_os.models import FundRecord
from gpdd_os.online_report_pipeline import run_online_report_workflow


def test_online_report_workflow_writes_pages_and_workbench(tmp_path: Path):
    out_dir = tmp_path / "online_report"
    result = run_online_report_workflow(
        project_id="project-001",
        project_name="测试项目",
        output_dir=out_dir,
        records={"funds": [FundRecord(fund_name="测试基金", paid_in_capital=100.0, distributed_amount=20.0)]},
    )

    assert result["pages"]
    assert (out_dir / "pages.json").exists()
    assert (out_dir / "assessments.json").exists()
    assert (out_dir / "online_workbench.html").exists()
    first_page_id = result["pages"][0]["page_id"]
    assert (out_dir / "slides" / first_page_id / "index.html").exists()
