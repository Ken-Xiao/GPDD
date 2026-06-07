# GPDD Online PPT Review And Revision Workflow Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the static report review direction with an online PPT workflow that evaluates source support, generates template-bound 16:9 HTML PPT pages, allows comments, proposes revisions, applies approved revisions, and updates the final report manifest.

**Architecture:** Keep the already completed project workspace and canonical report models as the base. Add an assessment layer (`PageAssessment`, `ModuleAssessment`, `EvidenceAssessment`), a template binding layer, a template-bound HTML PPT renderer, a comment and revision proposal layer, and a unified online workbench that shows PPT preview in the center with assessment/comment/proposal panels on the right.

**Tech Stack:** Python 3.11+, dataclasses, pathlib/json/html from the standard library, existing `gpdd_os` extractors, static HTML/CSS/JS for the first online workbench, no real PPTX generation in this phase.

---

## Supersession Note

This plan supersedes `docs/superpowers/plans/2026-06-07-gpdd-multi-project-html-report-workbench.md` after Task 2.

Keep these completed foundations:

- `gpdd_os/project_store.py`
- `gpdd_os/report_models.py`
- `tests/test_project_store.py`
- `tests/test_report_models.py`

Do not continue the old Task 3 as written. The report layer now starts with assessment and revision workflow objects, not static slide generation.

## File Structure

- Modify: `gpdd_os/report_models.py`
  - Add assessment, template binding, comment, revision, and slide page models.
- Create: `gpdd_os/template_registry.py`
  - Store first-pass GPDD content templates, visual templates, and data binding rules.
- Create: `gpdd_os/assessment_engine.py`
  - Run page, module, and evidence-level assessment before slide generation.
- Create: `gpdd_os/ppt_page_renderer.py`
  - Render assessed pages into 1920x1080 HTML PPT pages using RSM style tokens.
- Create: `gpdd_os/revision_engine.py`
  - Convert user comments into deterministic revision proposals.
- Create/Modify: `gpdd_os/online_workbench.py`
  - Build the online review workbench with left navigation, center preview, and right-side assessment/comment/proposal panels.
- Create: `gpdd_os/online_report_pipeline.py`
  - Orchestrate templates, assessment, rendering, comments, proposals, applied revisions, and final manifest.
- Modify: `gpdd_os/cli.py`
  - Add a command for generating the online PPT workflow outputs.

Tests:

- `tests/test_report_workflow_models.py`
- `tests/test_template_registry.py`
- `tests/test_assessment_engine.py`
- `tests/test_ppt_page_renderer.py`
- `tests/test_revision_engine.py`
- `tests/test_online_workbench.py`
- `tests/test_online_report_pipeline.py`

Because `pytest` is not installed in the current environment, each task includes direct Python smoke commands.

---

### Task 1: Extend Report Models For Assessment And Revisions

**Files:**
- Modify: `gpdd_os/report_models.py`
- Test: `tests/test_report_workflow_models.py`

- [x] **Step 1: Write the model test**

Create `tests/test_report_workflow_models.py`:

```python
from dataclasses import asdict

from gpdd_os.report_models import (
    AppliedRevision,
    Comment,
    DataBindingRule,
    EvidenceAssessment,
    ModuleAssessment,
    PageAssessment,
    PageRenderSnapshot,
    RevisionProposal,
    SlideModule,
    SlidePage,
    VisualTemplate,
    ContentTemplate,
)


def test_online_ppt_workflow_models_are_jsonable():
    visual = VisualTemplate(
        template_id="VT-rsm-default",
        name="RSM默认财务尽调页",
        visual_profile="rsm-insurance-results",
        canvas_width=1920,
        canvas_height=1080,
        template_family="gpdd_chart_card",
    )
    content = ContentTemplate(
        template_id="CT-fund-performance",
        name="基金业绩页",
        section_id="S4",
        module_types=["title", "takeaway", "fund_table", "source_note"],
    )
    binding = DataBindingRule(
        binding_id="BR-fund-performance",
        content_template_id="CT-fund-performance",
        required_inputs=["fund_name", "paid_in_capital", "distributed_amount"],
        optional_inputs=["nav", "tvpi"],
        evidence_types=["fund_operation_report", "calculation"],
    )
    evidence = EvidenceAssessment(
        evidence_id="EA-001",
        claim_id="C-001",
        claim_text="部分基金 DPI 处于较低水平",
        source_file="fund_project_records.json",
        source_pointer="funds[0]",
        source_type="calculation",
        evidence_strength="medium",
        language_guidance="使用审慎表达",
    )
    module_assessment = ModuleAssessment(
        module_id="M-title",
        module_type="title",
        required_fields=["claim_text"],
        available_fields=["claim_text"],
        assessment_status="ready",
        evidence_status="supported",
        language_risk="low",
    )
    page_assessment = PageAssessment(
        page_id="P-001",
        template_id="CT-fund-performance",
        section_id="S4",
        required_inputs=["fund_name", "paid_in_capital"],
        available_inputs=["fund_name", "paid_in_capital"],
        missing_inputs=[],
        assessment_status="ready",
        module_assessments=[module_assessment],
        evidence_assessments=[evidence],
    )
    slide_page = SlidePage(
        page_id="P-001",
        project_id="project-001",
        section_id="S4",
        title="基于现有资料，部分基金 DPI 处于较低水平，退出节奏仍需持续核验",
        visual_template_id="VT-rsm-default",
        content_template_id="CT-fund-performance",
        modules=[SlideModule("M-title", "title", "标题", ["基于现有资料，部分基金 DPI 处于较低水平"])],
        assessment=page_assessment,
        html_path="slides/P-001/index.html",
    )
    comment = Comment(
        comment_id="CM-001",
        page_id="P-001",
        target_type="title",
        target_id="M-title",
        comment_text="标题太武断，改得审慎一点",
        commenter="项目经理",
    )
    proposal = RevisionProposal(
        proposal_id="RP-001",
        comment_id="CM-001",
        page_id="P-001",
        target_type="title",
        target_id="M-title",
        original_text="部分基金 DPI 处于较低水平",
        proposed_text="基于现有资料，部分基金 DPI 处于较低水平",
        revision_reason="降低判断强度",
        evidence_impact="不改变事实，仅调整语气",
        language_impact="审慎表达",
    )
    applied = AppliedRevision(
        revision_id="AR-001",
        proposal_id="RP-001",
        applied_by="项目经理",
        affected_page_id="P-001",
        before_snapshot={"title": proposal.original_text},
        after_snapshot={"title": proposal.proposed_text},
    )
    snapshot = PageRenderSnapshot(page_id="P-001", html_path="slides/P-001/index.html", render_status="rendered")

    assert asdict(visual)["canvas_width"] == 1920
    assert asdict(content)["module_types"][0] == "title"
    assert asdict(binding)["required_inputs"][0] == "fund_name"
    assert asdict(slide_page)["assessment"]["assessment_status"] == "ready"
    assert asdict(comment)["status"] == "pending"
    assert asdict(proposal)["status"] == "proposed"
    assert asdict(applied)["affected_page_id"] == "P-001"
    assert asdict(snapshot)["render_status"] == "rendered"
```

- [x] **Step 2: Run smoke and confirm it fails**

```bash
PYTHONPATH=. python3 - <<'PY'
from tests.test_report_workflow_models import test_online_ppt_workflow_models_are_jsonable
test_online_ppt_workflow_models_are_jsonable()
print("report workflow models smoke passed")
PY
```

Expected before implementation: import failure for the new model names.

- [x] **Step 3: Extend `gpdd_os/report_models.py`**

Append these dataclasses to `gpdd_os/report_models.py`:

```python
@dataclass(frozen=True)
class VisualTemplate:
    template_id: str
    name: str
    visual_profile: str
    canvas_width: int = 1920
    canvas_height: int = 1080
    template_family: str = "gpdd_chart_card"
    css_tokens: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class ContentTemplate:
    template_id: str
    name: str
    section_id: str
    module_types: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class DataBindingRule:
    binding_id: str
    content_template_id: str
    required_inputs: list[str] = field(default_factory=list)
    optional_inputs: list[str] = field(default_factory=list)
    evidence_types: list[str] = field(default_factory=list)
    blocked_if_missing: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class EvidenceAssessment:
    evidence_id: str
    claim_id: str
    claim_text: str
    source_file: str
    source_pointer: str
    source_type: str
    evidence_strength: str
    freshness: str = "current"
    conflict_status: str = "none"
    language_guidance: str = ""


@dataclass(frozen=True)
class ModuleAssessment:
    module_id: str
    module_type: str
    required_fields: list[str] = field(default_factory=list)
    available_fields: list[str] = field(default_factory=list)
    missing_fields: list[str] = field(default_factory=list)
    evidence_status: str = "unsupported"
    language_risk: str = "medium"
    assessment_status: str = "manual_review_required"


@dataclass(frozen=True)
class PageAssessment:
    page_id: str
    template_id: str
    section_id: str
    required_inputs: list[str] = field(default_factory=list)
    available_inputs: list[str] = field(default_factory=list)
    missing_inputs: list[str] = field(default_factory=list)
    assessment_status: str = "manual_review_required"
    confidence: float = 0.0
    recommendation: str = "需人工判断"
    module_assessments: list[ModuleAssessment] = field(default_factory=list)
    evidence_assessments: list[EvidenceAssessment] = field(default_factory=list)


@dataclass(frozen=True)
class SlidePage:
    page_id: str
    project_id: str
    section_id: str
    title: str
    visual_template_id: str
    content_template_id: str
    modules: list[SlideModule] = field(default_factory=list)
    assessment: PageAssessment | None = None
    html_path: str = ""
    page_status: str = "generated"
    include_in_final: bool = False


@dataclass(frozen=True)
class Comment:
    comment_id: str
    page_id: str
    target_type: str
    target_id: str
    comment_text: str
    commenter: str
    created_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))
    status: str = "pending"


@dataclass(frozen=True)
class RevisionProposal:
    proposal_id: str
    comment_id: str
    page_id: str
    target_type: str
    target_id: str
    original_text: str
    proposed_text: str
    revision_reason: str
    evidence_impact: str
    language_impact: str
    status: str = "proposed"


@dataclass(frozen=True)
class AppliedRevision:
    revision_id: str
    proposal_id: str
    applied_by: str
    affected_page_id: str
    affected_module_id: str = ""
    before_snapshot: dict[str, Any] = field(default_factory=dict)
    after_snapshot: dict[str, Any] = field(default_factory=dict)
    applied_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))


@dataclass(frozen=True)
class PageRenderSnapshot:
    page_id: str
    html_path: str
    render_status: str
    rendered_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))
```

- [x] **Step 4: Run smoke**

Expected: `report workflow models smoke passed`

- [x] **Step 5: Compile check**

```bash
PYTHONPYCACHEPREFIX=/private/tmp/gpdd_pycache python3 -m compileall gpdd_os/report_models.py tests/test_report_workflow_models.py
```

Expected: compile succeeds.

- [x] **Step 6: Commit**

```bash
git add gpdd_os/report_models.py tests/test_report_workflow_models.py docs/superpowers/plans/2026-06-07-gpdd-online-ppt-review-and-revision-workflow.md
git commit -m "feat: add online PPT workflow models"
```

---

### Task 2: Add Template Registry And Binding Rules

**Files:**
- Create: `gpdd_os/template_registry.py`
- Test: `tests/test_template_registry.py`

- [x] **Step 1: Write template registry test**

Create `tests/test_template_registry.py`:

```python
from gpdd_os.template_registry import (
    get_default_binding_rules,
    get_default_content_templates,
    get_default_visual_templates,
)


def test_default_templates_include_fund_performance_page():
    visual_templates = get_default_visual_templates()
    content_templates = get_default_content_templates()
    binding_rules = get_default_binding_rules()

    assert visual_templates[0].canvas_width == 1920
    assert visual_templates[0].visual_profile == "rsm-insurance-results"

    fund_template = next(t for t in content_templates if t.template_id == "CT-fund-performance")
    assert "fund_table" in fund_template.module_types

    binding = next(b for b in binding_rules if b.content_template_id == "CT-fund-performance")
    assert "fund_name" in binding.required_inputs
    assert "paid_in_capital" in binding.required_inputs
    assert "fund_name" in binding.blocked_if_missing
```

- [x] **Step 2: Run smoke and confirm it fails**

```bash
PYTHONPATH=. python3 - <<'PY'
from tests.test_template_registry import test_default_templates_include_fund_performance_page
test_default_templates_include_fund_performance_page()
print("template registry smoke passed")
PY
```

Expected before implementation: import failure.

- [x] **Step 3: Implement `template_registry.py`**

Implement three functions:

```python
from __future__ import annotations

from gpdd_os.report_models import ContentTemplate, DataBindingRule, VisualTemplate


def get_default_visual_templates() -> list[VisualTemplate]:
    return [
        VisualTemplate(
            template_id="VT-rsm-default",
            name="RSM默认财务尽调页",
            visual_profile="rsm-insurance-results",
            canvas_width=1920,
            canvas_height=1080,
            template_family="gpdd_chart_card",
            css_tokens={
                "results_blue": "#0099D8",
                "results_navy": "#061B3A",
                "results_gray": "#6A6F76",
                "takeaway_gray": "#F3F3F3",
            },
        )
    ]


def get_default_content_templates() -> list[ContentTemplate]:
    return [
        ContentTemplate("CT-executive-summary", "报告摘要页", "S1", ["title", "takeaway", "finding_cards", "source_note"]),
        ContentTemplate("CT-manager-profile", "管理人概览页", "S3", ["title", "takeaway", "profile_cards", "source_note"]),
        ContentTemplate("CT-fund-performance", "基金业绩页", "S4", ["title", "takeaway", "fund_table", "source_note"]),
        ContentTemplate("CT-project-portfolio", "项目投资页", "S4", ["title", "takeaway", "project_table", "source_note"]),
        ContentTemplate("CT-risk-finding", "风险发现页", "S1", ["title", "takeaway", "finding_cards", "source_note"]),
    ]


def get_default_binding_rules() -> list[DataBindingRule]:
    return [
        DataBindingRule(
            binding_id="BR-fund-performance",
            content_template_id="CT-fund-performance",
            required_inputs=["fund_name", "paid_in_capital", "distributed_amount"],
            optional_inputs=["committed_capital", "nav", "tvpi"],
            evidence_types=["fund_operation_report", "calculation"],
            blocked_if_missing=["fund_name", "paid_in_capital"],
        ),
        DataBindingRule(
            binding_id="BR-project-portfolio",
            content_template_id="CT-project-portfolio",
            required_inputs=["project_name", "investment_amount"],
            optional_inputs=["latest_value", "distributed_amount"],
            evidence_types=["project_detail", "calculation"],
            blocked_if_missing=["project_name"],
        ),
        DataBindingRule(
            binding_id="BR-risk-finding",
            content_template_id="CT-risk-finding",
            required_inputs=["finding_title", "basis"],
            optional_inputs=["recommendation", "risk_level"],
            evidence_types=["finding", "source_file"],
            blocked_if_missing=["finding_title"],
        ),
    ]
```

- [x] **Step 4: Run smoke**

Expected: `template registry smoke passed`

- [x] **Step 5: Commit**

```bash
git add gpdd_os/template_registry.py tests/test_template_registry.py docs/superpowers/plans/2026-06-07-gpdd-online-ppt-review-and-revision-workflow.md
git commit -m "feat: add GPDD PPT template registry"
```

---

### Task 3: Add Page, Module, And Evidence Assessment Engine

**Files:**
- Create: `gpdd_os/assessment_engine.py`
- Test: `tests/test_assessment_engine.py`

- [x] **Step 1: Write assessment tests**

Create `tests/test_assessment_engine.py`:

```python
from gpdd_os.assessment_engine import assess_page_inputs
from gpdd_os.models import FundRecord
from gpdd_os.template_registry import get_default_binding_rules, get_default_content_templates


def test_assessment_ready_when_required_inputs_exist():
    template = next(t for t in get_default_content_templates() if t.template_id == "CT-fund-performance")
    binding = next(b for b in get_default_binding_rules() if b.content_template_id == template.template_id)
    funds = [FundRecord(fund_name="测试基金", paid_in_capital=100.0, distributed_amount=20.0)]

    assessment = assess_page_inputs(
        page_id="P-001",
        template=template,
        binding=binding,
        records={"funds": funds},
    )

    assert assessment.assessment_status == "ready"
    assert assessment.confidence >= 0.7
    assert assessment.module_assessments
    assert assessment.evidence_assessments
    assert assessment.missing_inputs == []


def test_assessment_blocked_when_required_inputs_missing():
    template = next(t for t in get_default_content_templates() if t.template_id == "CT-fund-performance")
    binding = next(b for b in get_default_binding_rules() if b.content_template_id == template.template_id)
    funds = [FundRecord(fund_name="", paid_in_capital=None, distributed_amount=None)]

    assessment = assess_page_inputs(
        page_id="P-002",
        template=template,
        binding=binding,
        records={"funds": funds},
    )

    assert assessment.assessment_status == "blocked"
    assert "fund_name" in assessment.missing_inputs
    assert "paid_in_capital" in assessment.missing_inputs
```

- [x] **Step 2: Run smoke and confirm it fails**

```bash
PYTHONPATH=. python3 - <<'PY'
from tests.test_assessment_engine import (
    test_assessment_blocked_when_required_inputs_missing,
    test_assessment_ready_when_required_inputs_exist,
)
test_assessment_ready_when_required_inputs_exist()
test_assessment_blocked_when_required_inputs_missing()
print("assessment engine smoke passed")
PY
```

Expected before implementation: import failure.

- [x] **Step 3: Implement `assessment_engine.py`**

Public function:

```python
def assess_page_inputs(
    page_id: str,
    template: ContentTemplate,
    binding: DataBindingRule,
    records: dict[str, object],
) -> PageAssessment:
    """Return page, module, and evidence assessments for one content template."""
```

Implementation rules:

- For `CT-fund-performance`, inspect `records["funds"]`.
- Treat a field as available if at least one fund has a non-empty value for it.
- If any `blocked_if_missing` field is missing, return `assessment_status="blocked"`.
- If required fields are present but optional fields are missing, return `assessment_status="partial"`.
- If all required fields are present and no required missing, return `assessment_status="ready"`.
- Create one `ModuleAssessment` per `template.module_types`.
- Create one `EvidenceAssessment` for each available required field.
- Use `evidence_strength="medium"` for extracted records and `source_type="structured_extract"`.

- [x] **Step 4: Run smoke**

Expected: `assessment engine smoke passed`

- [x] **Step 5: Commit**

```bash
git add gpdd_os/assessment_engine.py tests/test_assessment_engine.py docs/superpowers/plans/2026-06-07-gpdd-online-ppt-review-and-revision-workflow.md
git commit -m "feat: assess GPDD PPT page inputs"
```

---

### Task 4: Render Template-Bound 16:9 HTML PPT Pages

**Files:**
- Create: `gpdd_os/ppt_page_renderer.py`
- Test: `tests/test_ppt_page_renderer.py`

- [x] **Step 1: Write renderer test**

Create `tests/test_ppt_page_renderer.py`:

```python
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
```

- [x] **Step 2: Run smoke and confirm it fails**

```bash
PYTHONPATH=. python3 - <<'PY'
from pathlib import Path
from tests.test_ppt_page_renderer import test_render_slide_page_is_16_9_and_rsm_styled
import tempfile
with tempfile.TemporaryDirectory() as d:
    test_render_slide_page_is_16_9_and_rsm_styled(Path(d))
print("ppt page renderer smoke passed")
PY
```

Expected before implementation: import failure.

- [x] **Step 3: Implement `ppt_page_renderer.py`**

Required functions:

```python
def render_slide_page(page: SlidePage, project_name: str) -> str:
    """Return a complete standalone HTML document for one 16:9 PPT page."""


def write_slide_page(page: SlidePage, output_dir: Path, project_name: str) -> PageRenderSnapshot:
    """Write the page HTML to output_dir/page_id/index.html and return a render snapshot."""
```

HTML requirements:

- Use `.slide { width: 1920px; height: 1080px; }`.
- Use RSM bright blue `#0099D8`, navy `#061B3A`, gray `#6A6F76`.
- Render a title area, takeaway bar, module cards, assessment badge, source note, and page number.
- Escape all dynamic text with `html.escape`.
- Write to `output_dir / page.page_id / "index.html"`.

- [x] **Step 4: Run smoke**

Expected: `ppt page renderer smoke passed`

- [x] **Step 5: Commit**

```bash
git add gpdd_os/ppt_page_renderer.py tests/test_ppt_page_renderer.py docs/superpowers/plans/2026-06-07-gpdd-online-ppt-review-and-revision-workflow.md
git commit -m "feat: render assessed PPT pages as HTML"
```

---

### Task 5: Generate Revision Proposals From Comments

**Files:**
- Create: `gpdd_os/revision_engine.py`
- Test: `tests/test_revision_engine.py`

- [x] **Step 1: Write revision engine test**

Create `tests/test_revision_engine.py`:

```python
from gpdd_os.report_models import Comment
from gpdd_os.revision_engine import propose_revision_from_comment


def test_comment_generates_cautious_language_revision():
    comment = Comment(
        comment_id="CM-001",
        page_id="P-001",
        target_type="title",
        target_id="M-title",
        comment_text="标题太武断，改得审慎一点",
        commenter="项目经理",
    )
    proposal = propose_revision_from_comment(
        comment=comment,
        original_text="部分基金 DPI 仍处于较低水平，退出节奏存在明显压力",
    )

    assert proposal.comment_id == "CM-001"
    assert proposal.target_type == "title"
    assert "基于现有资料" in proposal.proposed_text
    assert "明显压力" not in proposal.proposed_text
    assert proposal.status == "proposed"
```

- [x] **Step 2: Run smoke and confirm it fails**

```bash
PYTHONPATH=. python3 - <<'PY'
from tests.test_revision_engine import test_comment_generates_cautious_language_revision
test_comment_generates_cautious_language_revision()
print("revision engine smoke passed")
PY
```

Expected before implementation: import failure.

- [x] **Step 3: Implement `revision_engine.py`**

Implement deterministic proposal logic:

```python
def propose_revision_from_comment(comment: Comment, original_text: str) -> RevisionProposal:
    """Return a deterministic revision proposal without applying it to the page."""
```

Rules:

- If comment contains `武断` or `审慎`, prefix proposed text with `基于现有资料，` unless already present.
- Replace `存在明显压力` with `仍需持续核验`.
- Replace `确定存在问题` with `需进一步核验`.
- Do not add any new numeric facts.
- Return `RevisionProposal` with:
  - `proposal_id=f"RP-{comment.comment_id}"`
  - `revision_reason="根据评论降低判断强度"`
  - `evidence_impact="不新增事实，仅调整表达"`
  - `language_impact="审慎表达"`

- [x] **Step 4: Run smoke**

Expected: `revision engine smoke passed`

- [x] **Step 5: Commit**

```bash
git add gpdd_os/revision_engine.py tests/test_revision_engine.py docs/superpowers/plans/2026-06-07-gpdd-online-ppt-review-and-revision-workflow.md
git commit -m "feat: propose PPT revisions from comments"
```

---

### Task 6: Build Online Review Workbench

**Files:**
- Create: `gpdd_os/online_workbench.py`
- Test: `tests/test_online_workbench.py`

- [x] **Step 1: Write workbench test**

Create `tests/test_online_workbench.py`:

```python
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
```

- [x] **Step 2: Run smoke and confirm it fails**

```bash
PYTHONPATH=. python3 - <<'PY'
from tests.test_online_workbench import test_online_workbench_contains_preview_comments_and_assessment_tabs
test_online_workbench_contains_preview_comments_and_assessment_tabs()
print("online workbench smoke passed")
PY
```

Expected before implementation: import failure.

- [x] **Step 3: Implement `online_workbench.py`**

Public function:

```python
def render_online_workbench(
    project_name: str,
    pages: list[SlidePage],
    comments: list[Comment],
    proposals: list[RevisionProposal],
) -> str:
    """Return a complete HTML workbench with preview, assessment, comment, and proposal panels."""
```

HTML requirements:

- Left panel: page list.
- Center panel: `<iframe>` preview for selected HTML page.
- Right panel: tabs named `资料评估`, `评论`, `修改建议`.
- Include embedded JSON for pages, comments, and proposals.
- Include JS function `selectPage(pageId)` that switches iframe `src`.
- Include JS function `downloadWorkflowState()` that downloads JSON state.

- [x] **Step 4: Run smoke**

Expected: `online workbench smoke passed`

- [x] **Step 5: Commit**

```bash
git add gpdd_os/online_workbench.py tests/test_online_workbench.py docs/superpowers/plans/2026-06-07-gpdd-online-ppt-review-and-revision-workflow.md
git commit -m "feat: render online PPT review workbench"
```

---

### Task 7: Orchestrate Online Report Workflow

**Files:**
- Create: `gpdd_os/online_report_pipeline.py`
- Modify: `gpdd_os/cli.py`
- Test: `tests/test_online_report_pipeline.py`

- [x] **Step 1: Write pipeline test**

Create `tests/test_online_report_pipeline.py`:

```python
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
```

- [x] **Step 2: Run smoke and confirm it fails**

```bash
PYTHONPATH=. python3 - <<'PY'
from pathlib import Path
from tests.test_online_report_pipeline import test_online_report_workflow_writes_pages_and_workbench
import tempfile
with tempfile.TemporaryDirectory() as d:
    test_online_report_workflow_writes_pages_and_workbench(Path(d))
print("online report pipeline smoke passed")
PY
```

Expected before implementation: import failure.

- [x] **Step 3: Implement `online_report_pipeline.py`**

Public function:

```python
def run_online_report_workflow(
    project_id: str,
    project_name: str,
    output_dir: Path,
    records: dict[str, object],
) -> dict[str, object]:
    """Run assessment, page rendering, workbench generation, and JSON persistence."""
```

Pipeline:

- Load default templates and binding rules.
- For each content template with a matching binding rule, call `assess_page_inputs`.
- Skip `blocked` pages.
- Create `SlidePage` objects for ready or partial assessments.
- Write individual HTML pages with `write_slide_page`.
- Write:
  - `pages.json`
  - `assessments.json`
  - `comments.json` as `[]`
  - `revision_proposals.json` as `[]`
  - `online_workbench.html`

- [x] **Step 4: Add CLI command**

Modify `gpdd_os/cli.py`:

- Add parser:

```python
online_parser = subparsers.add_parser("online-report", help="生成在线PPT审校工作流")
online_parser.add_argument("--project-id", type=str, required=True)
online_parser.add_argument("--project-name", type=str, required=True)
online_parser.add_argument("--output", type=Path, required=True)
```

- Add command branch:

```python
if args.command == "online-report":
    from gpdd_os.online_report_pipeline import run_online_report_workflow
    run_online_report_workflow(
        project_id=args.project_id,
        project_name=args.project_name,
        output_dir=args.output,
        records={"funds": _load_fund_records(args.output)},
    )
    print(f"在线PPT审校工作流已生成: {args.output / 'online_workbench.html'}")
    return 0
```

- [x] **Step 5: Run smoke**

Expected: `online report pipeline smoke passed`

- [x] **Step 6: Compile check**

```bash
PYTHONPYCACHEPREFIX=/private/tmp/gpdd_pycache python3 -m compileall gpdd_os tests
```

Expected: compile succeeds.

- [x] **Step 7: Commit**

```bash
git add gpdd_os/online_report_pipeline.py gpdd_os/cli.py tests/test_online_report_pipeline.py docs/superpowers/plans/2026-06-07-gpdd-online-ppt-review-and-revision-workflow.md
git commit -m "feat: orchestrate online PPT review workflow"
```

---

## Final Verification

- [x] **Run all direct smoke checks**

```bash
PYTHONPATH=. python3 - <<'PY'
from pathlib import Path
import tempfile

from tests.test_report_workflow_models import test_online_ppt_workflow_models_are_jsonable
from tests.test_template_registry import test_default_templates_include_fund_performance_page
from tests.test_assessment_engine import (
    test_assessment_blocked_when_required_inputs_missing,
    test_assessment_ready_when_required_inputs_exist,
)
from tests.test_ppt_page_renderer import test_render_slide_page_is_16_9_and_rsm_styled
from tests.test_revision_engine import test_comment_generates_cautious_language_revision
from tests.test_online_workbench import test_online_workbench_contains_preview_comments_and_assessment_tabs
from tests.test_online_report_pipeline import test_online_report_workflow_writes_pages_and_workbench

test_online_ppt_workflow_models_are_jsonable()
test_default_templates_include_fund_performance_page()
test_assessment_ready_when_required_inputs_exist()
test_assessment_blocked_when_required_inputs_missing()
test_comment_generates_cautious_language_revision()
test_online_workbench_contains_preview_comments_and_assessment_tabs()

with tempfile.TemporaryDirectory() as d:
    test_render_slide_page_is_16_9_and_rsm_styled(Path(d))
with tempfile.TemporaryDirectory() as d:
    test_online_report_workflow_writes_pages_and_workbench(Path(d))

print("all online PPT workflow smoke checks passed")
PY
```

Expected:

```text
all online PPT workflow smoke checks passed
```

- [x] **Run compile check**

```bash
PYTHONPYCACHEPREFIX=/private/tmp/gpdd_pycache python3 -m compileall gpdd_os tests
```

Expected: no syntax errors.

## Plan Self-Review

Spec coverage:

- HTML 16:9 在线预览: Task 4, Task 6, Task 7.
- 评论先生成修改建议，人工确认后应用: Task 5 and workflow model objects in Task 1.
- 页级、模块级、证据级评估: Task 1 and Task 3.
- 每页按模板生成: Task 2, Task 3, Task 4.
- 从底层数据和资料抽取内容进入 PPT: Task 3 and Task 7 use structured `records`; later tasks can expand sources beyond funds.
- 不生成真实 PPTX: plan only writes HTML and JSON.
- RSM 风格页面: Task 4.

Known implementation cautions:

- The old static workbench files may remain in the working tree. Do not delete them unless a later consolidation task explicitly removes or migrates them.
- Keep existing Phase 1 CLI commands working.
- Do not apply revision proposals automatically; this plan creates proposal data and UI state only.
