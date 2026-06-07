from __future__ import annotations

from typing import Any, Callable

from gpdd_os.report_models import (
    ContentTemplate,
    DataBindingRule,
    EvidenceAssessment,
    ModuleAssessment,
    PageAssessment,
)


# Registry of input detectors by template_id prefix or exact match
INPUT_DETECTORS: dict[str, Callable] = {}


def register_detector(template_id: str):
    """Decorator to register an input detector for a template type."""
    def wrapper(func):
        INPUT_DETECTORS[template_id] = func
        return func
    return wrapper


@register_detector("CT-fund-performance")
def _detect_fund_inputs(binding: DataBindingRule, records: dict[str, object]) -> list[str]:
    funds = records.get("funds")
    if not isinstance(funds, list) or not funds:
        return []
    available = []
    for field in binding.required_inputs + binding.optional_inputs:
        if any(_has_field_value(fund, field) for fund in funds):
            available.append(field)
    return list(dict.fromkeys(available))


@register_detector("CT-project-portfolio")
def _detect_project_inputs(binding: DataBindingRule, records: dict[str, object]) -> list[str]:
    projects = records.get("projects")
    if not isinstance(projects, list) or not projects:
        return []
    available = []
    for field in binding.required_inputs + binding.optional_inputs:
        if any(_has_field_value(proj, field) for proj in projects):
            available.append(field)
    return list(dict.fromkeys(available))


@register_detector("CT-financial-analysis")
def _detect_financial_inputs(binding: DataBindingRule, records: dict[str, object]) -> list[str]:
    """Detect inputs from financial statement records."""
    available = []
    for key in ["balance_sheets", "income_statements", "cash_flows"]:
        data = records.get(key)
        if isinstance(data, list) and data:
            for field in binding.required_inputs + binding.optional_inputs:
                if any(_has_field_value(item, field) for item in data):
                    available.append(field)
    return list(dict.fromkeys(available))


@register_detector("CT-management-fee")
def _detect_mgmt_fee_inputs(binding: DataBindingRule, records: dict[str, object]) -> list[str]:
    funds = records.get("funds")
    if not isinstance(funds, list) or not funds:
        return []
    available = []
    for field in binding.required_inputs + binding.optional_inputs:
        if any(_has_field_value(fund, field) for fund in funds):
            available.append(field)
    return list(dict.fromkeys(available))


def _detect_generic(binding: DataBindingRule, records: dict[str, object]) -> list[str]:
    """Fallback detector: scan all record lists for matching fields."""
    available = []
    for key, data in records.items():
        if isinstance(data, list):
            for field in binding.required_inputs + binding.optional_inputs:
                if any(_has_field_value(item, field) for item in data if item is not None):
                    available.append(field)
    return list(dict.fromkeys(available))


def _has_field_value(obj: Any, field: str) -> bool:
    """Check if an object has a non-empty value for a field (supports both dict and dataclass)."""
    if isinstance(obj, dict):
        value = obj.get(field)
    else:
        value = getattr(obj, field, None)
    return _has_value(value)


def _has_value(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    return True


def _available_inputs_for_template(
    template: ContentTemplate,
    binding: DataBindingRule,
    records: dict[str, object],
) -> list[str]:
    """Find available inputs using the registered detector, or fallback to generic."""
    detector = INPUT_DETECTORS.get(template.template_id, _detect_generic)
    return detector(binding, records)


def assess_page_inputs(
    page_id: str,
    template: ContentTemplate,
    binding: DataBindingRule,
    records: dict[str, object],
) -> PageAssessment:
    """Return page, module, and evidence assessments for one content template."""
    available_inputs = _available_inputs_for_template(template, binding, records)
    missing_required = [field for field in binding.required_inputs if field not in available_inputs]
    missing_blockers = [field for field in binding.blocked_if_missing if field not in available_inputs]

    if missing_blockers:
        assessment_status = "blocked"
        confidence = 0.2
        recommendation = "关键字段缺失，暂不建议生成该页"
    elif missing_required:
        assessment_status = "partial"
        confidence = 0.55
        recommendation = "必填字段部分缺失，需人工补充或确认"
    else:
        assessment_status = "ready"
        confidence = 0.85
        recommendation = "资料可支撑页面生成"

    module_assessments = [
        ModuleAssessment(
            module_id=f"{page_id}-{module_type}",
            module_type=module_type,
            required_fields=binding.required_inputs,
            available_fields=available_inputs,
            missing_fields=missing_required,
            evidence_status="supported" if assessment_status == "ready" else "partial",
            language_risk="low" if assessment_status == "ready" else "medium",
            assessment_status=assessment_status,
        )
        for module_type in template.module_types
    ]
    evidence_assessments = [
        EvidenceAssessment(
            evidence_id=f"{page_id}-{field}",
            claim_id=field,
            claim_text=f"{template.name}所需字段：{field}",
            source_file="records",
            source_pointer=f"{template.template_id}.{field}",
            source_type="structured_extract",
            evidence_strength="medium",
            language_guidance="使用审慎表达，并在页面脚注保留资料来源",
        )
        for field in binding.required_inputs
        if field in available_inputs
    ]

    return PageAssessment(
        page_id=page_id,
        template_id=template.template_id,
        section_id=template.section_id,
        required_inputs=binding.required_inputs,
        available_inputs=available_inputs,
        missing_inputs=missing_required,
        assessment_status=assessment_status,
        confidence=confidence,
        recommendation=recommendation,
        module_assessments=module_assessments,
        evidence_assessments=evidence_assessments,
    )
