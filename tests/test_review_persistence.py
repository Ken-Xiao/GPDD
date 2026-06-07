import tempfile
from pathlib import Path

from gpdd_os.review_models import FinalReportManifest, SlideDraft, SlideReview
from gpdd_os.review_persistence import (
    save_slide_drafts,
    load_slide_drafts,
    save_slide_review,
    load_slide_reviews,
    save_manifest,
    load_manifest,
    build_manifest_from_reviews,
)


def test_save_and_load_slide_drafts():
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        drafts = [
            SlideDraft(
                slide_id="SD-001",
                project_id="P1",
                section_id="S1",
                content_template_id="C-1",
                layout_id="L-cover",
                title="封面",
                review_status="待审核",
            ),
        ]
        save_slide_drafts(drafts, tmp_path / "drafts.json")
        loaded = load_slide_drafts(tmp_path / "drafts.json")

        assert len(loaded) == 1
        assert loaded[0].slide_id == "SD-001"
        assert loaded[0].title == "封面"


def test_save_and_load_reviews():
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        review = SlideReview(
            slide_id="SD-001",
            reviewer="PM",
            decision="加入最终报告",
            include_in_final=True,
            review_comment="OK",
            reviewed_at="2026-06-07T10:00:00",
        )
        path = tmp_path / "reviews.json"
        save_slide_review(review, path)
        save_slide_review(
            SlideReview(slide_id="SD-002", reviewer="PM", decision="不加入", include_in_final=False),
            path,
        )

        reviews = load_slide_reviews(path)
        assert len(reviews) == 2
        assert reviews[0].include_in_final is True
        assert reviews[1].include_in_final is False


def test_build_manifest_from_reviews():
    drafts = [
        SlideDraft(slide_id="SD-001", project_id="P1", section_id="S1",
                   content_template_id="C-1", layout_id="L-1", title="封面"),
        SlideDraft(slide_id="SD-002", project_id="P1", section_id="S2",
                   content_template_id="C-2", layout_id="L-2", title="摘要"),
        SlideDraft(slide_id="SD-003", project_id="P1", section_id="S3",
                   content_template_id="C-3", layout_id="L-3", title="基金"),
    ]
    reviews = [
        SlideReview(slide_id="SD-001", reviewer="PM", decision="加入", include_in_final=True),
        SlideReview(slide_id="SD-002", reviewer="PM", decision="加入", include_in_final=True),
        SlideReview(slide_id="SD-003", reviewer="PM", decision="不加入", include_in_final=False),
    ]

    manifest = build_manifest_from_reviews("P1", drafts, reviews)

    assert manifest.project_id == "P1"
    assert len(manifest.slides) == 2
    assert manifest.slides[0]["slide_id"] == "SD-001"
    assert manifest.slides[1]["slide_id"] == "SD-002"


def test_save_and_load_manifest():
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        manifest = FinalReportManifest(
            project_id="P1",
            report_version=1,
            slides=[{"slide_id": "SD-001", "title": "封面"}],
        )
        path = tmp_path / "manifest.json"
        save_manifest(manifest, path)
        loaded = load_manifest(path)

        assert loaded.project_id == "P1"
        assert len(loaded.slides) == 1
