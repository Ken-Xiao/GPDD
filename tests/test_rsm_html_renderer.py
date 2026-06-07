from pathlib import Path
from gpdd_os.rsm_html_renderer import render_slide_html, render_slides


def test_render_slide_html_contains_rsm_structure():
    slide = {
        "slide_id": "SL-001",
        "project_id": "P1",
        "section_id": "S3",
        "section_name": "目标基金管理人投资情况",
        "slide_order": 1,
        "visual_template_id": "gpdd_table_page",
        "module_id": "M-001",
        "module_type": "fund_performance",
        "title": "部分基金 DPI 仍处于较低水平",
        "takeaway": "退出节奏和估值兑现是后续核验重点",
        "facts": ["共识别 2 只基金", "DPI 指标需持续观察"],
        "findings": [],
        "metrics": {"fund_count": 2},
        "evidence_refs": ["E-001"],
        "source_note": "数据来源：项目资料室 · RSM 测算",
        "overflow_status": "fit",
        "pagination_group_id": "",
        "page_part": 1,
        "include_rule": "recommended_include",
        "confidence": 0.85,
    }

    html = render_slide_html(slide, project_name="测试项目")
    assert "1920px" in html
    assert "1080px" in html
    assert "RSM" in html or "rsm" in html
    assert "数据来源：项目资料室" in html
    assert "部分基金 DPI" in html
    assert "共识别 2 只基金" in html


def test_render_slides_writes_files(tmp_path):
    slides = [{
        "slide_id": "SL-001",
        "project_id": "P1",
        "section_id": "S3",
        "section_name": "投资情况",
        "slide_order": 1,
        "visual_template_id": "gpdd_table_page",
        "module_id": "M-001",
        "module_type": "fund_performance",
        "title": "测试标题",
        "takeaway": "测试要点",
        "facts": ["事实1"],
        "findings": [],
        "metrics": {},
        "evidence_refs": [],
        "source_note": "数据来源：项目资料室",
        "overflow_status": "fit",
        "pagination_group_id": "",
        "page_part": 1,
        "include_rule": "recommended_include",
        "confidence": 0.85,
    }]
    render_slides(slides, output_dir=tmp_path, project_name="测试项目")
    assert (tmp_path / "SL-001.html").exists()
    content = (tmp_path / "SL-001.html").read_text(encoding="utf-8")
    assert "测试标题" in content
