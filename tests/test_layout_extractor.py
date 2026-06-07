from pathlib import Path
import tempfile

from gpdd_os.layout_extractor import classify_slide_layout, extract_layout_templates


def _make_multi_layout_pptx(tmp_path: Path) -> Path:
    from pptx import Presentation
    from pptx.util import Inches, Emu

    prs = Presentation()
    prs.slide_width = Emu(12192000)
    prs.slide_height = Emu(6858000)

    # Slide 1: title-only -> cover
    slide1 = prs.slides.add_slide(prs.slide_layouts[0])
    if slide1.shapes.title:
        slide1.shapes.title.text = "封面标题"

    # Slide 2: text with a table -> table page
    slide2 = prs.slides.add_slide(prs.slide_layouts[5])
    slide2.shapes.add_table(4, 3, Inches(1), Inches(2), Inches(8), Inches(3))

    # Slide 3: multiple text boxes -> content page
    slide3 = prs.slides.add_slide(prs.slide_layouts[5])
    for i in range(5):
        txBox = slide3.shapes.add_textbox(Inches(1), Inches(0.5 * i + 1), Inches(8), Inches(0.4))
        txBox.text_frame.text = f"内容行 {i}"

    path = tmp_path / "multi_layout.pptx"
    prs.save(str(path))
    return path


def test_classify_slide_layout_cover():
    shapes_info = [{"type": "placeholder", "is_title": True, "has_table": False, "has_image": False}]
    result = classify_slide_layout(shapes_info, total_text_length=10)
    assert result in ("cover", "section_header")


def test_classify_slide_layout_table():
    shapes_info = [
        {"type": "placeholder", "is_title": True, "has_table": False, "has_image": False},
        {"type": "table", "is_title": False, "has_table": True, "has_image": False},
    ]
    result = classify_slide_layout(shapes_info, total_text_length=50)
    assert result == "table"


def test_extract_layout_templates_returns_list():
    with tempfile.TemporaryDirectory() as tmp:
        path = _make_multi_layout_pptx(Path(tmp))
        templates = extract_layout_templates(path)

        assert len(templates) >= 1
        layout_types = [t.layout_type for t in templates]
        assert "table" in layout_types or "content" in layout_types
