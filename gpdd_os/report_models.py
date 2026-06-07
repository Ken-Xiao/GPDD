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
class ReportSlideDraft:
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
class ReportSlideReview:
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
class ReportManifest:
    project_id: str
    report_version: str
    slides: list[str] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))
    created_by: str = "system"
    export_status: str = "manifest_ready"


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


# Re-export v1 classes from review_models for backward compatibility
from gpdd_os.review_models import (
    SlideDraft,
    SlideReview,
    FinalReportManifest,
)

__all__ = [
    "EvidenceRef",
    "ReportModule",
    "ReportSection",
    "SlideModule",
    "ReportSlideDraft",
    "ReportSlideReview",
    "ModuleReview",
    "ReportManifest",
    "VisualTemplate",
    "ContentTemplate",
    "DataBindingRule",
    "EvidenceAssessment",
    "ModuleAssessment",
    "PageAssessment",
    "SlidePage",
    "Comment",
    "RevisionProposal",
    "AppliedRevision",
    "PageRenderSnapshot",
    # Re-exported from review_models
    "SlideDraft",
    "SlideReview",
    "FinalReportManifest",
]
