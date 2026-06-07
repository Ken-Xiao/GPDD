# GPDD Multi-Project HTML Report Workbench Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the first working A+B version of the GPDD multi-project report workbench: isolated project workspaces, automatic report middleware, 16:9 HTML slide pages, overflow pagination, RSM-style rendering, page-level review, module-level review, and final report manifest.

**Architecture:** Keep the existing Phase 1 CLI and extractors, but route project work through `projects/{project_id}` workspaces. Convert extracted records into `ReportSection` / `ReportModule` middleware, plan modules into paginated `SlideDraft` objects, render each slide as a standalone 1920x1080 HTML page, and generate a unified review workbench that saves page and module decisions to JSON.

**Tech Stack:** Python 3.11+, dataclasses, pathlib/json/html from the standard library, existing `openpyxl` extractor stack, static HTML/CSS/JS, direct Python smoke checks because `pytest` is not currently installed in this environment.

---

## Current Context

The repository already has Phase 1 primitives:

- `gpdd_os/file_layer.py`: data room scanning and file bucket classification.
- `gpdd_os/excel_extractors.py`: workbook summaries and fund/project record extraction.
- `gpdd_os/ppt_extractors.py`: PPT slide text extraction and section inference.
- `gpdd_os/report_builder.py`: report outline and initial findings.
- `gpdd_os/cli.py`: Phase 1 commands plus uncommitted v2 command skeletons.

The working tree also currently contains untracked implementation drafts such as `gpdd_os/project_store.py`, `gpdd_os/review_models.py`, `gpdd_os/slide_generator.py`, `gpdd_os/review_workbench.py`, and related tests. Treat those as draft material: read them before editing, keep useful behavior, and normalize them to this plan rather than creating a parallel implementation.

## File Structure

Create or normalize these files:

- `gpdd_os/project_store.py`: create/list/load project workspaces and resolve subdirectories.
- `gpdd_os/report_models.py`: canonical dataclasses for `EvidenceRef`, `ReportModule`, `ReportSection`, `SlideDraft`, `SlideModule`, `SlideReview`, `ModuleReview`, `FinalReportManifest`.
- `gpdd_os/report_middleware.py`: convert extracted funds/projects/findings/files into report sections and modules with include rules.
- `gpdd_os/html_slide_planner.py`: convert report modules into paginated slide drafts using deterministic capacity rules.
- `gpdd_os/rsm_html_renderer.py`: render each `SlideDraft` into standalone 16:9 HTML using RSM-style CSS tokens.
- `gpdd_os/review_persistence.py`: save/load slide reviews, module reviews, and final report manifest.
- `gpdd_os/unified_workbench.py`: generate the project-level HTML review console with page and module review controls.
- `gpdd_os/pipeline.py`: orchestrate project-level scan, extract, findings, middleware, slides, workbench, and final manifest.
- `gpdd_os/cli.py`: expose `init`, `run`, `status`, `workbench`, and `finalize`.

Tests and checks:

- `tests/test_project_store.py`
- `tests/test_report_middleware.py`
- `tests/test_html_slide_planner.py`
- `tests/test_rsm_html_renderer.py`
- `tests/test_review_persistence.py`
- `tests/test_pipeline_v2.py`
- `tests/test_cli_v2.py`

Because `pytest` is not installed, every task includes a direct `python3 - <<'PY'` smoke command that can run in the current environment. If a future worker has pytest available, they can additionally run `PYTHONPATH=. python3 -m pytest tests/<file>.py -q`.

---

### Task 1: Normalize Project Workspaces

**Files:**
- Create/Modify: `gpdd_os/project_store.py`
- Test: `tests/test_project_store.py`

- [x] **Step 1: Write the project store test**

Create or replace `tests/test_project_store.py` with:

```python
from pathlib import Path

from gpdd_os.project_store import (
    PROJECT_SUBDIRS,
    create_project,
    get_project_path,
    list_projects,
    load_project,
    update_pipeline_status,
)


def test_create_project_workspace(tmp_path: Path):
    data_room = tmp_path / "data-room"
    data_room.mkdir()

    project = create_project(
        root=tmp_path / "projects",
        project_id="gc_phase_3",
        project_name="国策三期项目",
        client_name="测试客户",
        target_manager="国汽投资",
        data_room_path=data_room.as_posix(),
        visual_profile="rsm-insurance-results",
        report_language_profile="gpdd-case-style",
    )

    project_dir = tmp_path / "projects" / "gc_phase_3"
    assert project["project_id"] == "gc_phase_3"
    assert project["client_name"] == "测试客户"
    assert project["visual_profile"] == "rsm-insurance-results"
    assert project["pipeline_status"]["scan"] == "pending"
    assert (project_dir / "project.json").exists()
    for subdir in PROJECT_SUBDIRS:
        assert (project_dir / subdir).is_dir()

    loaded = load_project(tmp_path / "projects", "gc_phase_3")
    assert loaded["project_name"] == "国策三期项目"
    assert list_projects(tmp_path / "projects")[0]["project_id"] == "gc_phase_3"

    update_pipeline_status(tmp_path / "projects", "gc_phase_3", "scan", "completed")
    updated = load_project(tmp_path / "projects", "gc_phase_3")
    assert updated["pipeline_status"]["scan"] == "completed"
    assert updated["status"] == "进行中"
    assert get_project_path(tmp_path / "projects", "gc_phase_3", "report") == project_dir / "report"
```

- [x] **Step 2: Run the direct smoke test and verify it fails before implementation**

Run:

```bash
PYTHONPATH=. python3 - <<'PY'
from pathlib import Path
from tests.test_project_store import test_create_project_workspace
import tempfile
with tempfile.TemporaryDirectory() as d:
    test_create_project_workspace(Path(d))
print("project_store smoke passed")
PY
```

Expected before implementation: failure if `client_name`, `PROJECT_SUBDIRS`, or required directories are missing.

- [x] **Step 3: Implement `project_store.py`**

Use this exact public interface:

```python
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

PIPELINE_STEPS = [
    "scan",
    "extract",
    "calculate",
    "findings",
    "middleware",
    "slides",
    "workbench",
    "finalize",
]

PROJECT_SUBDIRS = [
    "data_room",
    "inventory",
    "extracted",
    "calculations",
    "findings",
    "report",
    "slides",
    "reviews",
    "final",
]


def create_project(
    root: Path,
    project_id: str,
    project_name: str,
    client_name: str,
    target_manager: str,
    data_room_path: str,
    target_fund: str = "",
    visual_ref_path: str = "",
    sample_report_paths: list[str] | None = None,
    visual_profile: str = "rsm-insurance-results",
    report_language_profile: str = "gpdd-case-style",
) -> dict[str, Any]:
    project_dir = root / project_id
    project_dir.mkdir(parents=True, exist_ok=True)
    for subdir in PROJECT_SUBDIRS:
        (project_dir / subdir).mkdir(exist_ok=True)

    project = {
        "project_id": project_id,
        "project_name": project_name,
        "client_name": client_name,
        "target_manager": target_manager,
        "target_fund": target_fund,
        "base_path": project_dir.as_posix(),
        "data_room_path": data_room_path,
        "visual_ref_path": visual_ref_path,
        "sample_report_paths": sample_report_paths or [],
        "visual_profile": visual_profile,
        "report_language_profile": report_language_profile,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "updated_at": datetime.now().isoformat(timespec="seconds"),
        "status": "已创建",
        "pipeline_status": {step: "pending" for step in PIPELINE_STEPS},
    }
    _save_project(project_dir / "project.json", project)
    return project


def load_project(root: Path, project_id: str) -> dict[str, Any]:
    path = root / project_id / "project.json"
    return json.loads(path.read_text(encoding="utf-8"))


def list_projects(root: Path) -> list[dict[str, Any]]:
    if not root.exists():
        return []
    projects = []
    for child in sorted(root.iterdir()):
        project_file = child / "project.json"
        if project_file.exists():
            projects.append(json.loads(project_file.read_text(encoding="utf-8")))
    return projects


def update_pipeline_status(root: Path, project_id: str, step: str, status: str) -> None:
    project = load_project(root, project_id)
    if step not in project["pipeline_status"]:
        raise ValueError(f"未知管线步骤: {step}")
    project["pipeline_status"][step] = status
    project["updated_at"] = datetime.now().isoformat(timespec="seconds")
    statuses = set(project["pipeline_status"].values())
    if statuses == {"completed"}:
        project["status"] = "已完成"
    elif "in_progress" in statuses or "completed" in statuses:
        project["status"] = "进行中"
    _save_project(root / project_id / "project.json", project)


def get_project_path(root: Path, project_id: str, subdir: str) -> Path:
    if subdir not in PROJECT_SUBDIRS:
        raise ValueError(f"未知项目目录: {subdir}")
    return root / project_id / subdir


def _save_project(path: Path, project: dict[str, Any]) -> None:
    path.write_text(json.dumps(project, ensure_ascii=False, indent=2), encoding="utf-8")
```

- [x] **Step 4: Run the smoke test**

Run the command from Step 2 again.

Expected: `project_store smoke passed`

- [x] **Step 5: Commit**

```bash
git add gpdd_os/project_store.py tests/test_project_store.py
git commit -m "feat: add GPDD project workspaces"
```

---

### Task 2: Add Canonical Report and Review Models

**Files:**
- Create/Modify: `gpdd_os/report_models.py`
- Test: `tests/test_report_models.py`

- [x] **Step 1: Write the model serialization test**

Create `tests/test_report_models.py`:

```python
from dataclasses import asdict

from gpdd_os.report_models import (
    EvidenceRef,
    FinalReportManifest,
    ModuleReview,
    ReportModule,
    ReportSection,
    SlideDraft,
    SlideModule,
    SlideReview,
)


def test_report_models_are_jsonable():
    evidence = EvidenceRef(
        evidence_id="E-001",
        source_file="fund_project_records.json",
        source_pointer="funds[0]",
        description="基金业绩抽取结果",
        confidence=0.92,
    )
    module = ReportModule(
        module_id="M-001",
        section_id="S4",
        module_type="fund_performance",
        title="在管基金业绩概览",
        claim="部分基金 DPI 仍处于较低水平",
        facts=["共识别 2 只基金"],
        metrics={"fund_count": 2},
        findings=["低 DPI 需关注"],
        evidence_refs=[evidence],
        source_files=["fund_project_records.json"],
        confidence=0.9,
        include_rule="recommended_include",
        review_status="module_pending",
    )
    section = ReportSection(
        section_id="S4",
        section_name="目标基金管理人投资情况",
        section_order=4,
        required_modules=["fund_performance"],
        optional_modules=["project_portfolio"],
        modules=[module],
    )
    slide_module = SlideModule(
        module_id="M-001",
        module_type="fund_performance",
        title="在管基金业绩概览",
        content=["共识别 2 只基金"],
        evidence_refs=["E-001"],
        review_status="module_pending",
        include_in_final=False,
    )
    slide = SlideDraft(
        slide_id="SL-001",
        project_id="P1",
        section_id="S4",
        slide_order=1,
        visual_template_id="gpdd_table_page",
        title="部分基金 DPI 仍处于较低水平，退出节奏仍需持续核验",
        takeaway="基于现有资料，基金退出和估值兑现仍是后续核验重点。",
        modules=[slide_module],
        evidence_refs=["E-001"],
        source_note="数据来源：项目资料室 · RSM 测算",
    )
    slide_review = SlideReview(slide_id="SL-001", reviewer="reviewer", decision="approved_for_final", include_in_final=True)
    module_review = ModuleReview(slide_id="SL-001", module_id="M-001", reviewer="reviewer", decision="module_approved", include_in_final=True)
    manifest = FinalReportManifest(project_id="P1", report_version="v1", slides=["SL-001"])

    payload = asdict(section)
    assert payload["modules"][0]["evidence_refs"][0]["evidence_id"] == "E-001"
    assert asdict(slide)["modules"][0]["module_id"] == "M-001"
    assert asdict(slide_review)["decision"] == "approved_for_final"
    assert asdict(module_review)["decision"] == "module_approved"
    assert asdict(manifest)["slides"] == ["SL-001"]
```

- [x] **Step 2: Run direct smoke**

```bash
PYTHONPATH=. python3 - <<'PY'
from tests.test_report_models import test_report_models_are_jsonable
test_report_models_are_jsonable()
print("report_models smoke passed")
PY
```

Expected before implementation: import failure.

- [x] **Step 3: Implement `report_models.py`**

```python
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass(frozen=True)
class EvidenceRef:
    evidence_id: str
    source_file: str
    source_pointer: str
    description: str
    confidence: float = 1.0


@dataclass(frozen=True)
class ReportModule:
    module_id: str
    section_id: str
    module_type: str
    title: str
    claim: str
    facts: list[str] = field(default_factory=list)
    metrics: dict[str, Any] = field(default_factory=dict)
    findings: list[str] = field(default_factory=list)
    evidence_refs: list[EvidenceRef] = field(default_factory=list)
    source_files: list[str] = field(default_factory=list)
    confidence: float = 1.0
    language_style: str = "gpdd-case-style"
    include_rule: str = "review_required"
    review_status: str = "module_pending"


@dataclass(frozen=True)
class ReportSection:
    section_id: str
    section_name: str
    section_order: int
    required_modules: list[str] = field(default_factory=list)
    optional_modules: list[str] = field(default_factory=list)
    modules: list[ReportModule] = field(default_factory=list)
    candidate_slides: list[str] = field(default_factory=list)
    review_status: str = "needs_review"


@dataclass(frozen=True)
class SlideModule:
    module_id: str
    module_type: str
    title: str
    content: list[str] = field(default_factory=list)
    table: list[list[str]] = field(default_factory=list)
    evidence_refs: list[str] = field(default_factory=list)
    review_status: str = "module_pending"
    include_in_final: bool = False


@dataclass(frozen=True)
class SlideDraft:
    slide_id: str
    project_id: str
    section_id: str
    slide_order: int
    visual_template_id: str
    title: str
    takeaway: str
    modules: list[SlideModule] = field(default_factory=list)
    subtitle: str = ""
    evidence_refs: list[str] = field(default_factory=list)
    source_note: str = "数据来源：项目资料室 · RSM 整理"
    overflow_status: str = "fit"
    pagination_group_id: str = ""
    page_part: int = 1
    html_path: str = ""
    review_status: str = "needs_review"
    include_in_final: bool = False


@dataclass(frozen=True)
class SlideReview:
    slide_id: str
    reviewer: str
    decision: str
    include_in_final: bool
    comment: str = ""
    reviewed_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))


@dataclass(frozen=True)
class ModuleReview:
    slide_id: str
    module_id: str
    reviewer: str
    decision: str
    include_in_final: bool
    comment: str = ""
    reviewed_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))


@dataclass(frozen=True)
class FinalReportManifest:
    project_id: str
    report_version: str
    slides: list[str] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))
    created_by: str = "system"
    export_status: str = "manifest_ready"
```

- [x] **Step 4: Run direct smoke**

Expected: `report_models smoke passed`

- [x] **Step 5: Commit**

```bash
git add gpdd_os/report_models.py tests/test_report_models.py
git commit -m "feat: add report middleware models"
```

---

### Task 3: Build Report Middleware From Extracted Data

**Files:**
- Create/Modify: `gpdd_os/report_middleware.py`
- Test: `tests/test_report_middleware.py`

- [ ] **Step 1: Write middleware tests**

```python
from gpdd_os.models import FindingRecord, FundRecord, ProjectRecord
from gpdd_os.report_middleware import build_report_middleware


def test_build_report_middleware_maps_records_to_sections():
    funds = [FundRecord(fund_name="测试基金", committed_capital=100.0, paid_in_capital=80.0, distributed_amount=10.0, nav=60.0)]
    projects = [ProjectRecord(fund_name="测试基金", project_name="测试项目", investment_amount=20.0, latest_value=25.0)]
    findings = [
        FindingRecord(
            title="测试基金 DPI 低于关注阈值",
            risk_level="中",
            basis="DPI 低于 0.5",
            recommendation="持续核验退出计划",
            related_section="目标基金管理人投资情况",
            evidence=["fund_project_records.json"],
        )
    ]

    sections = build_report_middleware(funds=funds, projects=projects, findings=findings)

    assert [s.section_name for s in sections] == [
        "报告摘要",
        "目标基金管理人基本情况",
        "目标基金管理人投资情况",
        "财务信息",
        "附录",
    ]
    investment_section = sections[2]
    module_types = [m.module_type for m in investment_section.modules]
    assert "fund_performance" in module_types
    assert "project_portfolio" in module_types
    assert "risk_finding" in module_types
    fund_module = next(m for m in investment_section.modules if m.module_type == "fund_performance")
    assert fund_module.include_rule == "recommended_include"
    assert fund_module.evidence_refs[0].source_file == "fund_project_records.json"
```

- [ ] **Step 2: Run direct smoke**

```bash
PYTHONPATH=. python3 - <<'PY'
from tests.test_report_middleware import test_build_report_middleware_maps_records_to_sections
test_build_report_middleware_maps_records_to_sections()
print("report_middleware smoke passed")
PY
```

Expected before implementation: import failure.

- [ ] **Step 3: Implement `report_middleware.py`**

Implement deterministic mapping only. Do not call AI from this module.

Required public function:

```python
def build_report_middleware(
    funds: list[FundRecord],
    projects: list[ProjectRecord],
    findings: list[FindingRecord],
) -> list[ReportSection]:
    ...
```

Rules:

- Always create sections: 报告摘要、目标基金管理人基本情况、目标基金管理人投资情况、财务信息、附录.
- Add `fund_performance` module if funds exist.
- Add `project_portfolio` module if projects exist.
- Add `risk_finding` module if findings exist.
- Add `appendix_table` module if funds or projects exist.
- Use `include_rule="review_required"` for sparse modules with no facts.
- Use `include_rule="recommended_include"` when source data exists.

Use this evidence helper:

```python
def _evidence(evidence_id: str, pointer: str, description: str) -> EvidenceRef:
    return EvidenceRef(
        evidence_id=evidence_id,
        source_file="fund_project_records.json",
        source_pointer=pointer,
        description=description,
        confidence=0.85,
    )
```

- [ ] **Step 4: Run direct smoke**

Expected: `report_middleware smoke passed`

- [ ] **Step 5: Commit**

```bash
git add gpdd_os/report_middleware.py tests/test_report_middleware.py
git commit -m "feat: build report middleware from extracted data"
```

---

### Task 4: Plan 16:9 HTML Slides With Pagination

**Files:**
- Create/Modify: `gpdd_os/html_slide_planner.py`
- Test: `tests/test_html_slide_planner.py`

- [ ] **Step 1: Write pagination tests**

```python
from gpdd_os.html_slide_planner import plan_slides
from gpdd_os.report_models import EvidenceRef, ReportModule, ReportSection


def _module(module_id: str, module_type: str, facts: list[str]) -> ReportModule:
    return ReportModule(
        module_id=module_id,
        section_id="S4",
        module_type=module_type,
        title=f"模块 {module_id}",
        claim="部分基金 DPI 仍处于较低水平，退出节奏仍需持续核验",
        facts=facts,
        evidence_refs=[EvidenceRef("E-001", "fund_project_records.json", "funds", "基金记录")],
        source_files=["fund_project_records.json"],
        include_rule="recommended_include",
    )


def test_plan_slides_splits_overloaded_modules():
    section = ReportSection(
        section_id="S4",
        section_name="目标基金管理人投资情况",
        section_order=4,
        modules=[
            _module("M-001", "fund_performance", [f"基金事实 {i}" for i in range(14)]),
            _module("M-002", "risk_finding", ["低 DPI 风险", "退出进度需核验"]),
        ],
    )

    slides = plan_slides(project_id="P1", sections=[section])

    assert len(slides) >= 2
    assert slides[0].overflow_status == "split"
    assert slides[0].pagination_group_id
    assert slides[0].source_note.startswith("数据来源：")
    assert all(slide.visual_template_id for slide in slides)
    assert all(slide.title for slide in slides)
```

- [ ] **Step 2: Run direct smoke**

```bash
PYTHONPATH=. python3 - <<'PY'
from tests.test_html_slide_planner import test_plan_slides_splits_overloaded_modules
test_plan_slides_splits_overloaded_modules()
print("html_slide_planner smoke passed")
PY
```

Expected before implementation: import failure.

- [ ] **Step 3: Implement `html_slide_planner.py`**

Public function:

```python
def plan_slides(project_id: str, sections: list[ReportSection]) -> list[SlideDraft]:
    ...
```

Capacity constants:

```python
FACTS_PER_SLIDE = 6
RISK_FINDINGS_PER_SLIDE = 5
TABLE_ROWS_PER_SLIDE = 10
```

Template mapping:

```python
TEMPLATE_BY_MODULE_TYPE = {
    "fund_performance": "gpdd_table_page",
    "project_portfolio": "gpdd_table_page",
    "risk_finding": "gpdd_finding_grid",
    "appendix_table": "gpdd_appendix_table",
}
```

Behavior:

- Skip modules with `include_rule == "exclude"`.
- Convert each `ReportModule` into one or more `SlideModule` chunks.
- If `len(module.facts) > FACTS_PER_SLIDE`, split facts into chunks.
- Use Chinese part suffix: `（一）`, `（二）`, `（三）`.
- Each generated `SlideDraft` must have:
  - `slide_id="SL-001"` style numbering.
  - `visual_template_id` from module mapping.
  - `source_note="数据来源：项目资料室 · RSM 整理"` unless evidence source contains `"RSM 测算"`.
  - `overflow_status="split"` for split groups, else `"fit"`.

- [ ] **Step 4: Run direct smoke**

Expected: `html_slide_planner smoke passed`

- [ ] **Step 5: Commit**

```bash
git add gpdd_os/html_slide_planner.py tests/test_html_slide_planner.py
git commit -m "feat: plan paginated HTML slide drafts"
```

---

### Task 5: Render RSM-Style Standalone HTML Slides

**Files:**
- Create/Modify: `gpdd_os/rsm_html_renderer.py`
- Test: `tests/test_rsm_html_renderer.py`

- [ ] **Step 1: Write renderer tests**

```python
from pathlib import Path

from gpdd_os.report_models import SlideDraft, SlideModule
from gpdd_os.rsm_html_renderer import render_slide_html, render_slides


def test_render_slide_html_contains_rsm_structure(tmp_path: Path):
    slide = SlideDraft(
        slide_id="SL-001",
        project_id="P1",
        section_id="S4",
        slide_order=1,
        visual_template_id="gpdd_table_page",
        title="部分基金 DPI 仍处于较低水平，退出节奏仍需持续核验",
        takeaway="基于现有资料，退出节奏和估值兑现是后续核验重点。",
        modules=[
            SlideModule(
                module_id="M-001",
                module_type="fund_performance",
                title="在管基金业绩概览",
                content=["共识别 2 只基金", "DPI 指标需持续观察"],
                evidence_refs=["E-001"],
            )
        ],
        source_note="数据来源：项目资料室 · RSM 测算",
    )

    html = render_slide_html(slide, project_name="测试项目")
    assert "width: 1920px" in html
    assert "height: 1080px" in html
    assert "RSM" in html
    assert "数据来源：项目资料室" in html
    assert "部分基金 DPI" in html

    render_slides([slide], output_dir=tmp_path, project_name="测试项目")
    assert (tmp_path / "SL-001" / "index.html").exists()
    assert (tmp_path / "SL-001" / "slide.json").exists()
```

- [ ] **Step 2: Run direct smoke**

```bash
PYTHONPATH=. python3 - <<'PY'
from pathlib import Path
from tests.test_rsm_html_renderer import test_render_slide_html_contains_rsm_structure
import tempfile
with tempfile.TemporaryDirectory() as d:
    test_render_slide_html_contains_rsm_structure(Path(d))
print("rsm_html_renderer smoke passed")
PY
```

Expected before implementation: import failure.

- [ ] **Step 3: Implement `rsm_html_renderer.py`**

Required functions:

```python
def render_slide_html(slide: SlideDraft, project_name: str) -> str:
    ...

def render_slides(slides: list[SlideDraft], output_dir: Path, project_name: str) -> None:
    ...
```

HTML requirements:

- Use `<!DOCTYPE html>` and `<html lang="zh-CN">`.
- Use a `.slide` div fixed to `1920px x 1080px`.
- Add RSM-style top brand bars using gray, green, and bright blue.
- Add a bright blue conclusion title.
- Add a right-top module pill showing section ID and visual template.
- Add a light gray takeaway bar.
- Render modules as cards.
- Add source note at bottom left and page number at bottom right.
- Escape all dynamic text with `html.escape`.

- [ ] **Step 4: Run direct smoke**

Expected: `rsm_html_renderer smoke passed`

- [ ] **Step 5: Commit**

```bash
git add gpdd_os/rsm_html_renderer.py tests/test_rsm_html_renderer.py
git commit -m "feat: render RSM-style HTML slides"
```

---

### Task 6: Persist Reviews and Final Manifest

**Files:**
- Create/Modify: `gpdd_os/review_persistence.py`
- Test: `tests/test_review_persistence.py`

- [ ] **Step 1: Write persistence tests**

```python
from pathlib import Path

from gpdd_os.report_models import ModuleReview, SlideReview
from gpdd_os.review_persistence import (
    build_final_manifest,
    load_module_reviews,
    load_slide_reviews,
    save_module_reviews,
    save_slide_reviews,
)


def test_reviews_and_manifest(tmp_path: Path):
    reviews_dir = tmp_path / "reviews"
    final_dir = tmp_path / "final"
    slide_reviews = [
        SlideReview(slide_id="SL-001", reviewer="user", decision="approved_for_final", include_in_final=True),
        SlideReview(slide_id="SL-002", reviewer="user", decision="workpaper_only", include_in_final=False),
    ]
    module_reviews = [
        ModuleReview(slide_id="SL-001", module_id="M-001", reviewer="user", decision="module_approved", include_in_final=True),
        ModuleReview(slide_id="SL-001", module_id="M-002", reviewer="user", decision="module_removed", include_in_final=False),
    ]

    save_slide_reviews(slide_reviews, reviews_dir / "slide_reviews.json")
    save_module_reviews(module_reviews, reviews_dir / "module_reviews.json")

    assert load_slide_reviews(reviews_dir / "slide_reviews.json")[0].slide_id == "SL-001"
    assert load_module_reviews(reviews_dir / "module_reviews.json")[1].decision == "module_removed"

    manifest = build_final_manifest(
        project_id="P1",
        report_version="v1",
        slide_reviews=slide_reviews,
        module_reviews=module_reviews,
        output_path=final_dir / "final_report_manifest.json",
    )
    assert manifest.slides == ["SL-001"]
    assert (final_dir / "final_report_manifest.json").exists()
```

- [ ] **Step 2: Run direct smoke**

```bash
PYTHONPATH=. python3 - <<'PY'
from pathlib import Path
from tests.test_review_persistence import test_reviews_and_manifest
import tempfile
with tempfile.TemporaryDirectory() as d:
    test_reviews_and_manifest(Path(d))
print("review_persistence smoke passed")
PY
```

Expected before implementation: failure if persistence is missing or incompatible.

- [ ] **Step 3: Implement persistence functions**

Use dataclass `asdict` for writes and constructor unpacking for reads.

Required public functions:

```python
def save_slide_reviews(reviews: list[SlideReview], path: Path) -> None: ...
def load_slide_reviews(path: Path) -> list[SlideReview]: ...
def save_module_reviews(reviews: list[ModuleReview], path: Path) -> None: ...
def load_module_reviews(path: Path) -> list[ModuleReview]: ...
def build_final_manifest(
    project_id: str,
    report_version: str,
    slide_reviews: list[SlideReview],
    module_reviews: list[ModuleReview],
    output_path: Path,
) -> FinalReportManifest: ...
```

Manifest rule:

- Include only slide reviews with `include_in_final=True` and `decision in {"approved_for_final", "locked"}`.
- Module review filtering will be used by UI and later PPTX export; first manifest stores included slide IDs.

- [ ] **Step 4: Run direct smoke**

Expected: `review_persistence smoke passed`

- [ ] **Step 5: Commit**

```bash
git add gpdd_os/review_persistence.py tests/test_review_persistence.py
git commit -m "feat: persist review decisions and final manifest"
```

---

### Task 7: Generate Unified Review Workbench

**Files:**
- Create/Modify: `gpdd_os/unified_workbench.py`
- Test: `tests/test_unified_workbench.py`

- [ ] **Step 1: Write workbench HTML test**

```python
from pathlib import Path

from gpdd_os.report_models import SlideDraft, SlideModule
from gpdd_os.unified_workbench import generate_unified_workbench


def test_generate_unified_workbench(tmp_path: Path):
    project_dir = tmp_path / "projects" / "p1"
    (project_dir / "slides").mkdir(parents=True)
    (project_dir / "project.json").write_text(
        '{"project_id":"p1","project_name":"测试项目","target_manager":"测试管理人"}',
        encoding="utf-8",
    )
    slide = SlideDraft(
        slide_id="SL-001",
        project_id="p1",
        section_id="S4",
        slide_order=1,
        visual_template_id="gpdd_table_page",
        title="部分基金 DPI 仍处于较低水平，退出节奏仍需持续核验",
        takeaway="基于现有资料，退出节奏和估值兑现是后续核验重点。",
        modules=[SlideModule("M-001", "fund_performance", "在管基金业绩概览", ["共识别 2 只基金"])],
        source_note="数据来源：项目资料室 · RSM 整理",
        html_path="slides/SL-001/index.html",
    )
    from dataclasses import asdict
    import json
    (project_dir / "slides" / "slide_drafts.json").write_text(
        json.dumps([asdict(slide)], ensure_ascii=False),
        encoding="utf-8",
    )

    html = generate_unified_workbench(project_dir)
    assert "PPT审核工作台" in html
    assert "module_approved" in html
    assert "approved_for_final" in html
    assert "SL-001" in html
```

- [ ] **Step 2: Run direct smoke**

```bash
PYTHONPATH=. python3 - <<'PY'
from pathlib import Path
from tests.test_unified_workbench import test_generate_unified_workbench
import tempfile
with tempfile.TemporaryDirectory() as d:
    test_generate_unified_workbench(Path(d))
print("unified_workbench smoke passed")
PY
```

Expected before implementation: failure if workbench does not support module review controls.

- [ ] **Step 3: Implement `generate_unified_workbench(project_dir)`**

Requirements:

- Read `project.json`.
- Read `slides/slide_drafts.json`.
- Render a three-panel HTML app:
  - Left: slide list grouped by section.
  - Center: iframe or link to standalone slide HTML.
  - Right: page review controls and module review controls.
- Include JavaScript state objects:
  - `slideReviews`
  - `moduleReviews`
- Include page decisions:
  - `approved_for_final`
  - `workpaper_only`
  - `rejected`
  - `needs_more_evidence`
  - `locked`
- Include module decisions:
  - `module_approved`
  - `module_removed`
  - `module_rewrite_requested`
  - `module_evidence_required`
- Provide a `downloadReviewJson()` function that exports review decisions as JSON from the browser.

- [ ] **Step 4: Run direct smoke**

Expected: `unified_workbench smoke passed`

- [ ] **Step 5: Commit**

```bash
git add gpdd_os/unified_workbench.py tests/test_unified_workbench.py
git commit -m "feat: generate page and module review workbench"
```

---

### Task 8: Wire the Project Pipeline and CLI

**Files:**
- Create/Modify: `gpdd_os/pipeline.py`
- Modify: `gpdd_os/cli.py`
- Test: `tests/test_pipeline_v2.py`, `tests/test_cli_v2.py`

- [ ] **Step 1: Write pipeline smoke test**

```python
from pathlib import Path

from gpdd_os.project_store import create_project
from gpdd_os.pipeline import run_step


def test_pipeline_generates_project_outputs(tmp_path: Path):
    data_room = tmp_path / "data_room"
    data_room.mkdir()
    (data_room / "说明.txt").write_text("测试资料", encoding="utf-8")
    projects_dir = tmp_path / "projects"
    create_project(
        projects_dir,
        project_id="p1",
        project_name="测试项目",
        client_name="测试客户",
        target_manager="测试管理人",
        data_room_path=data_room.as_posix(),
    )

    for step in ["scan", "extract", "findings", "middleware", "slides", "workbench", "finalize"]:
        run_step(projects_dir, "p1", step)

    project_dir = projects_dir / "p1"
    assert (project_dir / "inventory" / "file_inventory.json").exists()
    assert (project_dir / "report" / "report_sections.json").exists()
    assert (project_dir / "slides" / "slide_drafts.json").exists()
    assert (project_dir / "final" / "final_report_manifest.json").exists()
    assert (project_dir / "final" / "unified_workbench.html").exists()
```

- [ ] **Step 2: Write CLI smoke test**

```python
from pathlib import Path

from gpdd_os.cli import main


def test_cli_init_status_and_run(tmp_path: Path):
    data_room = tmp_path / "data_room"
    data_room.mkdir()
    projects_dir = tmp_path / "projects"

    assert main([
        "init",
        "--project-id", "p1",
        "--project-name", "测试项目",
        "--client-name", "测试客户",
        "--target-manager", "测试管理人",
        "--data-room", data_room.as_posix(),
        "--projects-dir", projects_dir.as_posix(),
    ]) == 0

    assert main(["status", "--project", "p1", "--projects-dir", projects_dir.as_posix()]) == 0
    assert main(["run", "--project", "p1", "--projects-dir", projects_dir.as_posix(), "--step", "scan"]) == 0
    assert (projects_dir / "p1" / "inventory" / "file_inventory.json").exists()
```

- [ ] **Step 3: Run direct smoke**

```bash
PYTHONPATH=. python3 - <<'PY'
from pathlib import Path
from tests.test_pipeline_v2 import test_pipeline_generates_project_outputs
from tests.test_cli_v2 import test_cli_init_status_and_run
import tempfile
with tempfile.TemporaryDirectory() as d:
    test_pipeline_generates_project_outputs(Path(d))
with tempfile.TemporaryDirectory() as d:
    test_cli_init_status_and_run(Path(d))
print("pipeline and cli v2 smoke passed")
PY
```

Expected before implementation: failure if CLI lacks `--client-name`, or pipeline does not generate required outputs.

- [ ] **Step 4: Implement `pipeline.py`**

Required public functions:

```python
def run_step(projects_dir: Path, project_id: str, step: str) -> None: ...
def run_all(projects_dir: Path, project_id: str) -> None: ...
```

Step behavior:

- `scan`: call `scan_data_room`, write `inventory/file_inventory.json`.
- `extract`: call Phase 1 `_run_extract` equivalent against project data room, write into `extracted/`.
- `findings`: load `extracted/fund_project_records.json`, call `build_initial_findings`, write `findings/initial_findings.json`.
- `middleware`: load funds/projects/findings, call `build_report_middleware`, write `report/report_sections.json`.
- `slides`: load `report/report_sections.json`, call `plan_slides`, write `slides/slide_drafts.json`, call `render_slides`.
- `workbench`: call `generate_unified_workbench`, write `final/unified_workbench.html`.
- `finalize`: call `build_final_manifest` with empty review lists if review files do not exist, write `final/final_report_manifest.json`.

- [ ] **Step 5: Modify `cli.py`**

Update `init` parser:

```python
init_parser.add_argument("--client-name", type=str, required=True)
```

Update `create_project(...)` call to pass `client_name=args.client_name`.

Keep Phase 1 commands unchanged.

- [ ] **Step 6: Run direct smoke**

Expected: `pipeline and cli v2 smoke passed`

- [ ] **Step 7: Run compile check**

```bash
PYTHONPYCACHEPREFIX=/private/tmp/gpdd_pycache python3 -m compileall gpdd_os tests
```

Expected: all files compile successfully.

- [ ] **Step 8: Commit**

```bash
git add gpdd_os/pipeline.py gpdd_os/cli.py tests/test_pipeline_v2.py tests/test_cli_v2.py
git commit -m "feat: wire multi-project report workbench pipeline"
```

---

## Final Verification

- [ ] **Run all direct smoke checks**

```bash
PYTHONPATH=. python3 - <<'PY'
from pathlib import Path
import tempfile

from tests.test_project_store import test_create_project_workspace
from tests.test_report_models import test_report_models_are_jsonable
from tests.test_report_middleware import test_build_report_middleware_maps_records_to_sections
from tests.test_html_slide_planner import test_plan_slides_splits_overloaded_modules
from tests.test_rsm_html_renderer import test_render_slide_html_contains_rsm_structure
from tests.test_review_persistence import test_reviews_and_manifest
from tests.test_unified_workbench import test_generate_unified_workbench
from tests.test_pipeline_v2 import test_pipeline_generates_project_outputs
from tests.test_cli_v2 import test_cli_init_status_and_run

test_report_models_are_jsonable()
test_build_report_middleware_maps_records_to_sections()
test_plan_slides_splits_overloaded_modules()

with tempfile.TemporaryDirectory() as d:
    test_create_project_workspace(Path(d))
with tempfile.TemporaryDirectory() as d:
    test_render_slide_html_contains_rsm_structure(Path(d))
with tempfile.TemporaryDirectory() as d:
    test_reviews_and_manifest(Path(d))
with tempfile.TemporaryDirectory() as d:
    test_generate_unified_workbench(Path(d))
with tempfile.TemporaryDirectory() as d:
    test_pipeline_generates_project_outputs(Path(d))
with tempfile.TemporaryDirectory() as d:
    test_cli_init_status_and_run(Path(d))

print("all GPDD multi-project workbench smoke checks passed")
PY
```

Expected:

```text
all GPDD multi-project workbench smoke checks passed
```

- [ ] **Run compile check**

```bash
PYTHONPYCACHEPREFIX=/private/tmp/gpdd_pycache python3 -m compileall gpdd_os tests
```

Expected: no syntax errors.

- [ ] **Run real-project smoke on current data room if available**

```bash
PYTHONPATH=. python3 -m gpdd_os.cli init \
  --project-id guoqi_smoke \
  --project-name "国汽智联财务尽调" \
  --client-name "内部测试" \
  --target-manager "国汽投资" \
  --data-room "财务尽调2.6" \
  --projects-dir outputs/v2/projects

PYTHONPATH=. python3 -m gpdd_os.cli run \
  --project guoqi_smoke \
  --projects-dir outputs/v2/projects

PYTHONPATH=. python3 -m gpdd_os.cli status \
  --project guoqi_smoke \
  --projects-dir outputs/v2/projects
```

Expected files:

- `outputs/v2/projects/guoqi_smoke/project.json`
- `outputs/v2/projects/guoqi_smoke/inventory/file_inventory.json`
- `outputs/v2/projects/guoqi_smoke/report/report_sections.json`
- `outputs/v2/projects/guoqi_smoke/slides/slide_drafts.json`
- `outputs/v2/projects/guoqi_smoke/final/unified_workbench.html`
- `outputs/v2/projects/guoqi_smoke/final/final_report_manifest.json`

---

## Plan Self-Review

Spec coverage:

- 多项目隔离: Task 1 and Task 8.
- 自动抽取到报告中间件: Task 3 and Task 8.
- 每页独立 16:9 HTML PPT: Task 4 and Task 5.
- 内容超出自动分页: Task 4.
- RSM Consulting PPT 风格 HTML: Task 5.
- 案例语言风格: Task 3 claims/titles plus Task 5 source and conclusion structure.
- 页级审核: Task 6 and Task 7.
- 模块级审核: Task 6 and Task 7.
- 最终报告清单: Task 6 and Task 8.

Known implementation cautions:

- Read existing untracked draft files before editing; do not discard user or prior-agent work.
- Keep Phase 1 `scan`, `extract`, and `build-report` CLI behavior working.
- Do not introduce network dependencies or browser runtime requirements in Phase 1.
- Do not generate true PPTX in this plan.
