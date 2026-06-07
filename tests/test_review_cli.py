import json
import tempfile
from pathlib import Path

from gpdd_os.cli import main


def _make_test_pptx(tmp_path: Path, name: str = "ref.pptx") -> Path:
    from pptx import Presentation
    from pptx.util import Emu

    prs = Presentation()
    prs.slide_width = Emu(12192000)
    prs.slide_height = Emu(6858000)
    slide = prs.slides.add_slide(prs.slide_layouts[0])
    if slide.shapes.title:
        slide.shapes.title.text = "测试视觉参考"
    path = tmp_path / name
    prs.save(str(path))
    return path


def _make_sample_report(tmp_path: Path, name: str = "sample_report.pptx") -> Path:
    from pptx import Presentation
    from pptx.util import Emu

    prs = Presentation()
    prs.slide_width = Emu(12192000)
    prs.slide_height = Emu(6858000)

    for title_text in ["创新工场 财务尽职调查报告", "目录", "报告摘要", "在管基金概览", "附录"]:
        slide = prs.slides.add_slide(prs.slide_layouts[0])
        if slide.shapes.title:
            slide.shapes.title.text = title_text

    path = tmp_path / name
    prs.save(str(path))
    return path


def test_review_bench_command_generates_html():
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        ref_pptx = _make_test_pptx(tmp_path)
        sample_pptx = _make_sample_report(tmp_path)
        output = tmp_path / "outputs"

        code = main([
            "review-bench",
            "--project-name", "测试项目",
            "--visual-ref", str(ref_pptx),
            "--sample-reports", str(sample_pptx),
            "--output", str(output),
        ])

        assert code == 0
        html_path = output / "review_workbench.html"
        assert html_path.exists()
        content = html_path.read_text(encoding="utf-8")
        assert "PPT审核工作台" in content
        assert "测试项目" in content


def test_review_bench_saves_drafts_json():
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        ref_pptx = _make_test_pptx(tmp_path)
        sample_pptx = _make_sample_report(tmp_path)
        output = tmp_path / "outputs"

        main([
            "review-bench",
            "--project-name", "测试项目",
            "--visual-ref", str(ref_pptx),
            "--sample-reports", str(sample_pptx),
            "--output", str(output),
        ])

        assert (output / "slide_drafts.json").exists()
        assert (output / "visual_theme.json").exists()
        assert (output / "content_templates.json").exists()
        assert (output / "layout_templates.json").exists()


def test_review_bench_with_fund_data():
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        ref_pptx = _make_test_pptx(tmp_path)
        sample_pptx = _make_sample_report(tmp_path)
        output = tmp_path / "outputs"
        output.mkdir(parents=True, exist_ok=True)

        fund_data = {
            "funds": [{"fund_name": "测试基金", "committed_capital": 10000, "paid_in_capital": 8000,
                        "invested_amount": 6000, "distributed_amount": 1200, "nav": 7000}],
            "projects": [],
        }
        (output / "fund_project_records.json").write_text(
            json.dumps(fund_data, ensure_ascii=False), encoding="utf-8"
        )

        code = main([
            "review-bench",
            "--project-name", "测试项目",
            "--visual-ref", str(ref_pptx),
            "--sample-reports", str(sample_pptx),
            "--output", str(output),
        ])

        assert code == 0
        content = (output / "review_workbench.html").read_text(encoding="utf-8")
        assert "测试基金" in content
