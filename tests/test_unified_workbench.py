import json
import tempfile
from pathlib import Path

from gpdd_os.unified_workbench import generate_unified_workbench


def _make_project_data(tmp: str) -> Path:
    tmp_path = Path(tmp)
    project_dir = tmp_path / "test-001"
    for d in ["inventory", "extracted", "calculations", "findings", "templates", "review", "exports"]:
        (project_dir / d).mkdir(parents=True)

    (project_dir / "project.json").write_text(json.dumps({
        "project_id": "test-001", "project_name": "测试项目GPDD",
        "target_manager": "测试管理人", "status": "进行中",
        "pipeline_status": {"scan": "completed", "extract": "completed",
                            "calculate": "completed", "validate": "completed",
                            "findings": "completed", "templates": "completed",
                            "slides": "completed", "workbench": "pending", "export": "pending"},
    }, ensure_ascii=False))

    (project_dir / "inventory" / "file_inventory.json").write_text(json.dumps([
        {"file_name": "test.xlsx", "file_bucket": "财务资料", "extension": ".xlsx", "size_bytes": 1000,
         "relative_path": "test.xlsx", "parse_status": "待解析"},
    ], ensure_ascii=False))

    (project_dir / "findings" / "findings.json").write_text(json.dumps([
        {"title": "DPI偏低", "risk_level": "中", "basis": "测试基金 DPI 0.15",
         "recommendation": "关注退出进度", "related_section": "投资情况", "evidence": []},
    ], ensure_ascii=False))

    (project_dir / "calculations" / "validation_report.json").write_text(json.dumps([
        {"level": "警告", "entity_type": "FundRecord", "entity_name": "测试基金",
         "field": "nav", "message": "NAV为负值", "value": -100},
    ], ensure_ascii=False))

    (project_dir / "review" / "slide_drafts.json").write_text(json.dumps([
        {"slide_id": "SD-001", "project_id": "test-001", "title": "封面", "section_id": "封面",
         "content_template_id": "C-1", "layout_id": "L-cover",
         "review_status": "待审核", "suggested_decision": "建议加入",
         "subtitle": "", "body_blocks": ["封面内容"], "tables": [], "charts": [], "images": [],
         "findings": [], "evidence_refs": [], "missing_inputs": [],
         "generation_reason": "系统生成"},
    ], ensure_ascii=False))

    return project_dir


def test_generate_unified_workbench_produces_html():
    with tempfile.TemporaryDirectory() as tmp:
        project_dir = _make_project_data(tmp)
        html = generate_unified_workbench(project_dir)
        assert "<!DOCTYPE html>" in html
        assert "测试项目GPDD" in html


def test_unified_workbench_has_all_tabs():
    with tempfile.TemporaryDirectory() as tmp:
        project_dir = _make_project_data(tmp)
        html = generate_unified_workbench(project_dir)
        assert "项目概览" in html
        assert "资料室" in html
        assert "发现清单" in html
        assert "PPT审核" in html


def test_unified_workbench_shows_real_data():
    with tempfile.TemporaryDirectory() as tmp:
        project_dir = _make_project_data(tmp)
        html = generate_unified_workbench(project_dir)
        assert "DPI偏低" in html
        assert "SD-001" in html
        assert "test.xlsx" in html


def test_unified_workbench_shows_pipeline_progress():
    with tempfile.TemporaryDirectory() as tmp:
        project_dir = _make_project_data(tmp)
        html = generate_unified_workbench(project_dir)
        assert "已完成" in html or "completed" in html


def test_unified_workbench_shows_validation():
    with tempfile.TemporaryDirectory() as tmp:
        project_dir = _make_project_data(tmp)
        html = generate_unified_workbench(project_dir)
        assert "NAV" in html or "验证" in html
