from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

from gpdd_os.review_models import FinalReportManifest, SlideDraft, SlideReview


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def save_slide_drafts(drafts: list[SlideDraft], path: Path) -> None:
    _write_json(path, [asdict(d) for d in drafts])


def load_slide_drafts(path: Path) -> list[SlideDraft]:
    data = _read_json(path)
    return [SlideDraft(**item) for item in data]


def save_slide_review(review: SlideReview, path: Path) -> None:
    existing: list[dict[str, Any]] = []
    if path.exists():
        existing = _read_json(path)
    existing.append(asdict(review))
    _write_json(path, existing)


def load_slide_reviews(path: Path) -> list[SlideReview]:
    data = _read_json(path)
    return [SlideReview(**item) for item in data]


def save_manifest(manifest: FinalReportManifest, path: Path) -> None:
    _write_json(path, asdict(manifest))


def load_manifest(path: Path) -> FinalReportManifest:
    data = _read_json(path)
    return FinalReportManifest(**data)


def build_manifest_from_reviews(
    project_id: str,
    drafts: list[SlideDraft],
    reviews: list[SlideReview],
) -> FinalReportManifest:
    approved_ids = {r.slide_id for r in reviews if r.include_in_final}

    slides: list[dict[str, Any]] = []
    for draft in drafts:
        if draft.slide_id in approved_ids:
            slides.append({
                "slide_id": draft.slide_id,
                "title": draft.title,
                "section": draft.section_id,
                "content_template_id": draft.content_template_id,
                "layout_id": draft.layout_id,
                "review_status": "已通过",
            })

    return FinalReportManifest(
        project_id=project_id,
        report_version=1,
        slides=slides,
    )
