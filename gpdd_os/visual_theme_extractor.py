from __future__ import annotations

from collections import Counter
from pathlib import Path

from pptx import Presentation

from gpdd_os.review_models import VisualTheme


def _collect_fonts_and_colors(prs: Presentation) -> tuple[Counter[str], Counter[str]]:
    """Walk all text runs in all slides, collecting font names and RGB colors."""
    font_counter: Counter[str] = Counter()
    color_counter: Counter[str] = Counter()

    for slide in prs.slides:
        for shape in slide.shapes:
            if not shape.has_text_frame:
                continue
            for paragraph in shape.text_frame.paragraphs:
                for run in paragraph.runs:
                    if run.font.name:
                        font_counter[run.font.name] += 1
                    if run.font.color and run.font.color.type is not None:
                        try:
                            rgb = run.font.color.rgb
                            if rgb is not None:
                                color_counter[str(rgb)] += 1
                        except (AttributeError, TypeError):
                            pass

    return font_counter, color_counter


def _collect_theme_colors(prs: Presentation) -> dict[str, str]:
    """Try to extract theme colors from the slide master's theme."""
    colors: dict[str, str] = {}
    try:
        slide_master = prs.slide_masters[0]
        theme_element = slide_master.element.find(
            ".//{http://schemas.openxmlformats.org/drawingml/2006/main}theme"
        )
        if theme_element is not None:
            for clr_scheme in theme_element.findall(
                ".//{http://schemas.openxmlformats.org/drawingml/2006/main}clrScheme"
            ):
                for child in clr_scheme:
                    tag = child.tag.split("}")[-1] if "}" in child.tag else child.tag
                    srgb = child.find(
                        "{http://schemas.openxmlformats.org/drawingml/2006/main}srgbClr"
                    )
                    if srgb is not None:
                        colors[tag] = srgb.get("val", "")
    except Exception:
        pass
    return colors


def extract_visual_theme(path: Path, theme_id: str = "T1", name: str = "参考PPT视觉主题") -> VisualTheme:
    prs = Presentation(str(path))
    font_counter, color_counter = _collect_fonts_and_colors(prs)
    theme_colors = _collect_theme_colors(prs)

    # Primary font = most frequent; rest are secondary
    primary_font = ""
    secondary_fonts: list[str] = []
    if font_counter:
        ranked_fonts = font_counter.most_common()
        primary_font = ranked_fonts[0][0]
        secondary_fonts = [f for f, _ in ranked_fonts[1:]]

    # Build palette from slide content colors and theme colors
    palette: dict[str, str] = {}
    for hex_color, count in color_counter.most_common(20):
        palette[f"内容色_{hex_color}"] = hex_color
    for label, hex_color in theme_colors.items():
        palette[f"主题色_{label}"] = hex_color

    return VisualTheme(
        theme_id=theme_id,
        name=name,
        source_ppt_path=str(path),
        slide_width=prs.slide_width,
        slide_height=prs.slide_height,
        primary_font=primary_font,
        secondary_fonts=secondary_fonts,
        palette=palette,
    )
