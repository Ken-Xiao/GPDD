from gpdd_os.online_workbench import render_online_workbench
from gpdd_os.report_models import Comment, PageAssessment, RevisionProposal, SlideModule, SlidePage


def test_online_workbench_contains_preview_comments_and_assessment_tabs():
    page = SlidePage(
        page_id="P-001",
        project_id="project-001",
        section_id="S4",
        title="基于现有资料，部分基金 DPI 处于较低水平",
        visual_template_id="VT-rsm-default",
        content_template_id="CT-fund-performance",
        modules=[SlideModule("M-title", "title", "标题", ["基于现有资料，部分基金 DPI 处于较低水平"])],
        assessment=PageAssessment(page_id="P-001", template_id="CT-fund-performance", section_id="S4", assessment_status="ready"),
        html_path="slides/P-001/index.html",
    )
    comment = Comment("CM-001", "P-001", "title", "M-title", "标题太武断", "项目经理")
    proposal = RevisionProposal(
        "RP-CM-001",
        "CM-001",
        "P-001",
        "title",
        "M-title",
        "部分基金 DPI 处于较低水平",
        "基于现有资料，部分基金 DPI 处于较低水平",
        "根据评论降低判断强度",
        "不新增事实",
        "审慎表达",
    )

    html = render_online_workbench(
        project_name="测试项目",
        pages=[page],
        comments=[comment],
        proposals=[proposal],
    )

    assert "在线PPT生成与审校工作台" in html
    assert "资料评估" in html
    assert "评论" in html
    assert "修改建议" in html
    assert "slides/P-001/index.html" in html
    assert "CM-001" in html
    assert "RP-CM-001" in html
