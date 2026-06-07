from gpdd_os.review_models import (
    FinalReportManifest,
    GPDDContentTemplate,
    SlideLayoutTemplate,
    SlideDraft,
    SlideReview,
    VisualTheme,
)


def test_visual_theme_has_required_fields():
    theme = VisualTheme(
        theme_id="T1",
        name="GPDD Standard",
        source_ppt_path="slides.pptx",
        slide_width=12192000,
        slide_height=6858000,
        primary_font="Noto Sans SC",
        secondary_fonts=["Courier New", "Georgia"],
        palette={"深蓝": "00153D", "亮蓝": "009CDE", "灰": "63666A", "白": "FFFFFF"},
    )
    assert theme.primary_font == "Noto Sans SC"
    assert theme.palette["深蓝"] == "00153D"
    assert theme.slide_width == 12192000


def test_slide_layout_template_has_regions():
    layout = SlideLayoutTemplate(
        layout_id="L1",
        name="三栏矩阵页",
        source_slide_ids=[5, 12, 23],
        layout_type="matrix",
        regions={"title": {"x": 0, "y": 0, "w": 12192000, "h": 800000}},
        density_level="high",
    )
    assert layout.layout_type == "matrix"
    assert "title" in layout.regions


def test_gpdd_content_template_has_section_and_data():
    template = GPDDContentTemplate(
        content_template_id="C1",
        name="在管基金概览",
        report_section="目标基金管理人投资情况",
        required_data_objects=["FundRecord"],
        recommended_layout_types=["table", "matrix"],
        default_title_pattern="在管基金概览",
    )
    assert template.report_section == "目标基金管理人投资情况"
    assert "FundRecord" in template.required_data_objects


def test_slide_draft_tracks_generation_reason():
    draft = SlideDraft(
        slide_id="SD-001",
        project_id="P1",
        section_id="S4",
        content_template_id="C1",
        layout_id="L1",
        title="在管基金概览",
        body_blocks=["基金A：规模10亿，DPI 0.35"],
        findings=["历史基金 DPI 偏低"],
        evidence_refs=["fund_project_records.json"],
        generation_reason="系统根据基金业绩数据自动生成",
        suggested_decision="建议加入",
        review_status="待审核",
    )
    assert draft.review_status == "待审核"
    assert draft.suggested_decision == "建议加入"


def test_slide_review_records_decision():
    review = SlideReview(
        slide_id="SD-001",
        reviewer="项目经理",
        decision="加入最终报告",
        include_in_final=True,
        review_comment="数据准确，纳入终稿",
        reviewed_at="2026-06-07T10:30:00",
    )
    assert review.include_in_final is True


def test_final_report_manifest_holds_ordered_slides():
    manifest = FinalReportManifest(
        project_id="P1",
        report_version=1,
        slides=[
            {"slide_id": "SD-001", "title": "在管基金概览", "section": "投资情况", "review_status": "已通过"},
            {"slide_id": "SD-005", "title": "报告摘要", "section": "报告摘要", "review_status": "已通过"},
        ],
    )
    assert len(manifest.slides) == 2
    assert manifest.report_version == 1
