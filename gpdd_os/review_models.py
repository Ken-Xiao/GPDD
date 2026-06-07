from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class VisualTheme:
    theme_id: str
    name: str
    source_ppt_path: str
    slide_width: int
    slide_height: int
    primary_font: str
    secondary_fonts: list[str] = field(default_factory=list)
    palette: dict[str, str] = field(default_factory=dict)
    background_styles: list[dict[str, Any]] = field(default_factory=list)
    title_styles: dict[str, Any] = field(default_factory=dict)
    body_styles: dict[str, Any] = field(default_factory=dict)
    table_styles: dict[str, Any] = field(default_factory=dict)


@dataclass
class SlideLayoutTemplate:
    layout_id: str
    name: str
    source_slide_ids: list[int] = field(default_factory=list)
    layout_type: str = "generic"
    regions: dict[str, dict[str, Any]] = field(default_factory=dict)
    density_level: str = "medium"


@dataclass
class GPDDContentTemplate:
    content_template_id: str
    name: str
    report_section: str
    required_data_objects: list[str] = field(default_factory=list)
    optional_data_objects: list[str] = field(default_factory=list)
    recommended_layout_types: list[str] = field(default_factory=list)
    default_title_pattern: str = ""
    default_narrative_pattern: str = ""
    required_evidence_types: list[str] = field(default_factory=list)


@dataclass
class SlideDraft:
    slide_id: str
    project_id: str
    section_id: str
    content_template_id: str
    layout_id: str
    title: str
    subtitle: str = ""
    body_blocks: list[str] = field(default_factory=list)
    tables: list[list[list[str]]] = field(default_factory=list)
    charts: list[dict[str, Any]] = field(default_factory=list)
    images: list[str] = field(default_factory=list)
    findings: list[str] = field(default_factory=list)
    evidence_refs: list[str] = field(default_factory=list)
    missing_inputs: list[str] = field(default_factory=list)
    generation_reason: str = ""
    suggested_decision: str = "建议人工判断"
    review_status: str = "待审核"


@dataclass
class SlideReview:
    slide_id: str
    reviewer: str
    decision: str
    include_in_final: bool = False
    review_comment: str = ""
    requested_changes: str = ""
    reviewed_at: str = ""


@dataclass
class FinalReportManifest:
    project_id: str
    report_version: int = 1
    slides: list[dict[str, Any]] = field(default_factory=list)
    created_at: str = ""
    created_by: str = ""
    export_status: str = "未导出"
