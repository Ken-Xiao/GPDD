from __future__ import annotations

from pathlib import Path
from typing import Any

from pptx import Presentation

from gpdd_os.review_models import SlideLayoutTemplate


def _shape_info(shape: Any) -> dict[str, Any]:
    has_image = False
    try:
        has_image = shape.shape_type is not None and shape.shape_type == 13  # MSO_SHAPE_TYPE.PICTURE
    except Exception:
        pass

    is_title = False
    try:
        is_title = getattr(shape, "is_placeholder", False) and getattr(shape.placeholder_format, "idx", -1) == 0
    except Exception:
        pass

    return {
        "type": "table" if shape.has_table else ("placeholder" if getattr(shape, "is_placeholder", False) else "shape"),
        "is_title": is_title,
        "has_table": shape.has_table,
        "has_image": has_image,
    }


def classify_slide_layout(
    shapes_info: list[dict[str, Any]],
    total_text_length: int,
) -> str:
    has_table = any(s["has_table"] for s in shapes_info)
    has_image = any(s["has_image"] for s in shapes_info)
    shape_count = len(shapes_info)
    has_title = any(s["is_title"] for s in shapes_info)

    if has_table:
        return "table"
    if has_image and total_text_length < 200:
        return "image_text"
    if shape_count <= 2 and total_text_length < 50:
        if has_title:
            return "cover"
        return "section_header"
    if total_text_length > 500:
        return "high_density"
    return "content"


def _density_level(layout_type: str) -> str:
    return {
        "cover": "low",
        "section_header": "low",
        "table": "high",
        "high_density": "high",
        "image_text": "medium",
        "content": "medium",
    }.get(layout_type, "medium")


def extract_layout_templates(path: Path) -> list[SlideLayoutTemplate]:
    prs = Presentation(str(path))
    type_slides: dict[str, list[int]] = {}

    for slide_index, slide in enumerate(prs.slides, start=1):
        shapes_info = [_shape_info(shape) for shape in slide.shapes]
        total_text = sum(
            len(shape.text_frame.text) for shape in slide.shapes if shape.has_text_frame
        )
        layout_type = classify_slide_layout(shapes_info, total_text)
        type_slides.setdefault(layout_type, []).append(slide_index)

    templates: list[SlideLayoutTemplate] = []
    for layout_type, slide_ids in type_slides.items():
        templates.append(
            SlideLayoutTemplate(
                layout_id=f"L-{layout_type}",
                name=layout_type,
                source_slide_ids=slide_ids,
                layout_type=layout_type,
                density_level=_density_level(layout_type),
            )
        )

    return templates
