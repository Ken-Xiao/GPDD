from gpdd_os.content_template_extractor import (
    GPDD_PAGE_TYPES,
    match_slide_to_content_type,
    extract_content_templates_from_slides,
)


def test_gpdd_page_types_covers_design_doc():
    expected_names = [
        "封面页", "目录页", "报告摘要页", "主要发现页", "交易背景页",
        "管理人基本情况页", "股权结构和组织架构页", "团队与激励页",
        "制度与内控页", "在管基金概览页", "基金业绩复算页",
        "项目投资情况页", "项目退出和分红页", "估值复核页",
        "财务报表分析页", "管理费复核页", "资本账户复核页",
        "开放问题页", "附录页",
    ]
    type_names = [pt["name"] for pt in GPDD_PAGE_TYPES]
    for name in expected_names:
        assert name in type_names, f"缺少页型: {name}"


def test_match_slide_to_content_type():
    assert match_slide_to_content_type("报告摘要") == "报告摘要页"
    assert match_slide_to_content_type("在管基金概览") == "在管基金概览页"
    assert match_slide_to_content_type("目标基金管理人基本情况") == "管理人基本情况页"
    assert match_slide_to_content_type("不可识别的标题") is None


def test_extract_content_templates_from_slides():
    slides = [
        {"页码": 1, "文本": ["创新工场", "财务尽职调查报告"]},
        {"页码": 2, "文本": ["目录"]},
        {"页码": 3, "文本": ["报告摘要", "主要发现如下"]},
        {"页码": 5, "文本": ["在管基金概览", "基金A", "基金B"]},
        {"页码": 10, "文本": ["附录"]},
    ]

    templates = extract_content_templates_from_slides(slides)

    names = [t.name for t in templates]
    assert "封面页" in names
    assert "目录页" in names
    assert "报告摘要页" in names
    assert "在管基金概览页" in names
    assert "附录页" in names
