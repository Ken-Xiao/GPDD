from gpdd_os.ppt_extractors import infer_sections_from_slide_texts


def test_infer_sections_from_slide_texts():
    slides = [
        {"页码": 1, "文本": ["创新工场项目", "财务尽职调查报告"]},
        {"页码": 2, "文本": ["目录", "1.", "报告摘要", "2.", "交易背景", "3.", "目标基金管理人基本情况"]},
        {"页码": 5, "文本": ["报告摘要"]},
        {"页码": 10, "文本": ["交易背景"]},
    ]

    sections = infer_sections_from_slide_texts(slides)

    assert sections[0].title == "报告摘要"
    assert sections[1].title == "交易背景"
    assert sections[2].title == "目标基金管理人基本情况"
