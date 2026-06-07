from gpdd_os.report_models import Comment
from gpdd_os.revision_engine import propose_revision_from_comment


def test_comment_generates_cautious_language_revision():
    comment = Comment(
        comment_id="CM-001",
        page_id="P-001",
        target_type="title",
        target_id="M-title",
        comment_text="标题太武断，改得审慎一点",
        commenter="项目经理",
    )
    proposal = propose_revision_from_comment(
        comment=comment,
        original_text="部分基金 DPI 仍处于较低水平，退出节奏存在明显压力",
    )

    assert proposal.comment_id == "CM-001"
    assert proposal.target_type == "title"
    assert "基于现有资料" in proposal.proposed_text
    assert "明显压力" not in proposal.proposed_text
    assert proposal.status == "proposed"
