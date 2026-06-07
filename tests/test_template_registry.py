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
