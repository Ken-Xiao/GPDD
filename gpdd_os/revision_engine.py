from __future__ import annotations

from gpdd_os.report_models import Comment, RevisionProposal


def propose_revision_from_comment(comment: Comment, original_text: str) -> RevisionProposal:
    """Return a deterministic revision proposal without applying it to the page."""
    proposed_text = original_text
    proposed_text = proposed_text.replace("存在明显压力", "仍需持续核验")
    proposed_text = proposed_text.replace("确定存在问题", "需进一步核验")

    if ("武断" in comment.comment_text or "审慎" in comment.comment_text) and not proposed_text.startswith("基于现有资料"):
        proposed_text = f"基于现有资料，{proposed_text}"

    return RevisionProposal(
        proposal_id=f"RP-{comment.comment_id}",
        comment_id=comment.comment_id,
        page_id=comment.page_id,
        target_type=comment.target_type,
        target_id=comment.target_id,
        original_text=original_text,
        proposed_text=proposed_text,
        revision_reason="根据评论降低判断强度",
        evidence_impact="不新增事实，仅调整表达",
        language_impact="审慎表达",
    )
