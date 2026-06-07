from pathlib import Path

from gpdd_os.visual_theme_extractor import extract_visual_theme


def _make_test_pptx(tmp_path: Path) -> Path:
    """Create a minimal PPTX for testing via python-pptx."""
    from pptx import Presentation
    from pptx.util import Pt, Emu
    from pptx.dml.color import RGBColor

    prs = Presentation()
    prs.slide_width = Emu(12192000)   # 16:9
    prs.slide_height = Emu(6858000)

    slide_layout = prs.slide_layouts[0]
    slide = prs.slides.add_slide(slide_layout)
    title = slide.shapes.title
    if title is not None:
        title.text = "测试标题"
        for paragraph in title.text_frame.paragraphs:
            for run in paragraph.runs:
                run.font.name = "Noto Sans SC"
                run.font.size = Pt(28)
                run.font.color.rgb = RGBColor(0x00, 0x15, 0x3D)

    path = tmp_path / "test_visual.pptx"
    prs.save(str(path))
    return path


def test_extract_visual_theme_reads_dimensions():
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        path = _make_test_pptx(Path(tmp))
        theme = extract_visual_theme(path)

        assert theme.slide_width == 12192000
        assert theme.slide_height == 6858000
        assert theme.source_ppt_path == str(path)


def test_extract_visual_theme_collects_fonts():
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        path = _make_test_pptx(Path(tmp))
        theme = extract_visual_theme(path)

        all_fonts = [theme.primary_font] + theme.secondary_fonts
        assert "Noto Sans SC" in all_fonts


def test_extract_visual_theme_collects_colors():
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        path = _make_test_pptx(Path(tmp))
        theme = extract_visual_theme(path)

        assert len(theme.palette) > 0
