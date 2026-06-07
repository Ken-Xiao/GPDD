from pathlib import Path

from gpdd_os.ppt_page_renderer import render_slide_page, write_slide_page
from gpdd_os.report_models import PageAssessment, SlideModule, SlidePage


def test_render_slide_page_is_16_9_and_rsm_styled(tmp_path: Path):
    page = SlidePage(
        page_id="P-001",
        project_id="project-001",
        section_id="S4",
        title="基于现有资料，部分基金 DPI 处于较低水平，退出节奏仍需持续核验",
        visual_template_id="VT-rsm-default",
        content_template_id="CT-fund-performance",
        modules=[SlideModule("M-001", "fund_table", "基金业绩表", ["测试基金：DPI 0.20"])],
        assessment=PageAssessment(
            page_id="P-001",
            template_id="CT-fund-performance",
            section_id="S4",
            assessment_status="ready",
            recommendation="可以生成候选页",
        ),
    )

    html = render_slide_page(page, project_name="测试项目")
    assert "width: 1920px" in html
    assert "height: 1080px" in html
    assert "PPT在线预览" not in html
    assert "RSM" in html
    assert "数据来源：项目资料室" in html
    assert "基于现有资料" in html

    snapshot = write_slide_page(page, tmp_path, project_name="测试项目")
    assert snapshot.render_status == "rendered"
    assert (tmp_path / "P-001" / "index.html").exists()
