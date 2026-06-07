from gpdd_os.review_models import SlideDraft, VisualTheme
from gpdd_os.review_workbench import generate_review_html


def _make_theme():
    return VisualTheme(
        theme_id="T1",
        name="Test",
        source_ppt_path="test.pptx",
        slide_width=12192000,
        slide_height=6858000,
        primary_font="Noto Sans SC",
        palette={"深蓝": "00153D", "亮蓝": "009CDE"},
    )


def _make_drafts():
    return [
        SlideDraft(
            slide_id="SD-001", project_id="P1", section_id="封面",
            content_template_id="C-1", layout_id="L-cover",
            title="测试项目 财务尽职调查报告",
            body_blocks=["[封面]"],
            review_status="待审核", suggested_decision="建议加入",
        ),
        SlideDraft(
            slide_id="SD-002", project_id="P1", section_id="报告摘要",
            content_template_id="C-3", layout_id="L-content",
            title="报告摘要",
            body_blocks=["共发现 2 项风险"],
            findings=["DPI偏低", "管理费偏高"],
            evidence_refs=["fund_project_records.json"],
            review_status="待审核", suggested_decision="建议加入",
        ),
        SlideDraft(
            slide_id="SD-003", project_id="P1", section_id="投资情况",
            content_template_id="C-10", layout_id="L-table",
            title="在管基金概览",
            tables=[[["基金", "规模"], ["基金A", "10000"]]],
            evidence_refs=["fund_project_records.json"],
            missing_inputs=["估值数据"],
            review_status="待审核", suggested_decision="建议补资料",
        ),
    ]


def test_generate_review_html_produces_valid_html():
    html = generate_review_html(
        project_name="测试项目GPDD",
        theme=_make_theme(),
        drafts=_make_drafts(),
    )
    assert "<!DOCTYPE html>" in html
    assert "测试项目GPDD" in html
    assert "PPT审核工作台" in html


def test_generate_review_html_contains_three_panels():
    html = generate_review_html(
        project_name="测试项目",
        theme=_make_theme(),
        drafts=_make_drafts(),
    )
    assert "slide-list" in html
    assert "slide-preview" in html
    assert "review-panel" in html


def test_generate_review_html_includes_all_slides():
    html = generate_review_html(
        project_name="测试项目",
        theme=_make_theme(),
        drafts=_make_drafts(),
    )
    assert "SD-001" in html
    assert "SD-002" in html
    assert "SD-003" in html
    assert "在管基金概览" in html


def test_generate_review_html_applies_theme_colors():
    html = generate_review_html(
        project_name="测试项目",
        theme=_make_theme(),
        drafts=_make_drafts(),
    )
    assert "00153D" in html
    assert "Noto Sans SC" in html


def test_generate_review_html_includes_review_actions():
    html = generate_review_html(
        project_name="测试项目",
        theme=_make_theme(),
        drafts=_make_drafts(),
    )
    assert "加入最终报告" in html
    assert "仅保留底稿" in html


def test_generate_review_html_shows_missing_inputs():
    html = generate_review_html(
        project_name="测试项目",
        theme=_make_theme(),
        drafts=_make_drafts(),
    )
    assert "估值数据" in html


def test_generate_review_html_has_export_function():
    html = generate_review_html(
        project_name="测试项目",
        theme=_make_theme(),
        drafts=_make_drafts(),
    )
    assert "exportReviewResults" in html or "export" in html.lower()
