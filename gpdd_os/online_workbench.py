from __future__ import annotations

from dataclasses import asdict
from html import escape
import json

from gpdd_os.report_models import Comment, RevisionProposal, SlidePage


def render_online_workbench(
    project_name: str,
    pages: list[SlidePage],
    comments: list[Comment],
    proposals: list[RevisionProposal],
) -> str:
    """Return a complete HTML workbench with preview, assessment, comment, and proposal panels."""
    first_src = pages[0].html_path if pages else ""
    state = {
        "project_name": project_name,
        "pages": [asdict(page) for page in pages],
        "comments": [asdict(comment) for comment in comments],
        "proposals": [asdict(proposal) for proposal in proposals],
    }
    state_json = json.dumps(state, ensure_ascii=False, indent=2)

    page_items = "\n".join(
        f"""<button class="page-item" type="button" onclick="selectPage('{escape(page.page_id)}')">
          <span>{escape(page.page_id)}</span>
          <strong>{escape(page.title)}</strong>
        </button>"""
        for page in pages
    )
    assessment_items = "\n".join(
        f"""<article class="panel-card" data-page-id="{escape(page.page_id)}">
          <h3>{escape(page.page_id)} · {escape(page.assessment.assessment_status if page.assessment else "manual_review_required")}</h3>
          <p>{escape(page.assessment.recommendation if page.assessment else "需人工判断")}</p>
        </article>"""
        for page in pages
    )
    comment_items = "\n".join(
        f"""<article class="panel-card" data-page-id="{escape(comment.page_id)}">
          <h3>{escape(comment.comment_id)} · {escape(comment.commenter)}</h3>
          <p>{escape(comment.comment_text)}</p>
        </article>"""
        for comment in comments
    )
    proposal_items = "\n".join(
        f"""<article class="panel-card" data-page-id="{escape(proposal.page_id)}">
          <h3>{escape(proposal.proposal_id)} · {escape(proposal.status)}</h3>
          <p><strong>原文：</strong>{escape(proposal.original_text)}</p>
          <p><strong>建议：</strong>{escape(proposal.proposed_text)}</p>
        </article>"""
        for proposal in proposals
    )

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<title>{escape(project_name)} - 在线PPT生成与审校工作台</title>
<style>
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    min-height: 100vh;
    background: #F4F6F8;
    color: #061B3A;
    font-family: "Noto Sans SC", "Microsoft YaHei", Arial, sans-serif;
  }}
  header {{
    height: 68px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 0 24px;
    background: #061B3A;
    color: #FFFFFF;
  }}
  header h1 {{
    margin: 0;
    font-size: 22px;
    font-weight: 700;
    letter-spacing: 0;
  }}
  header button {{
    border: 0;
    border-radius: 6px;
    padding: 10px 14px;
    background: #0099D8;
    color: #FFFFFF;
    cursor: pointer;
  }}
  .workspace {{
    display: grid;
    grid-template-columns: 300px minmax(760px, 1fr) 420px;
    gap: 16px;
    padding: 16px;
    height: calc(100vh - 68px);
  }}
  aside, main, section {{
    min-height: 0;
    background: #FFFFFF;
    border: 1px solid #DDE3EA;
    border-radius: 8px;
  }}
  .left {{
    padding: 16px;
    overflow: auto;
  }}
  .page-item {{
    width: 100%;
    display: grid;
    gap: 8px;
    margin-bottom: 10px;
    padding: 14px;
    border: 1px solid #DDE3EA;
    border-radius: 6px;
    background: #FFFFFF;
    color: #061B3A;
    text-align: left;
    cursor: pointer;
  }}
  .page-item span {{
    color: #0099D8;
    font-size: 13px;
    font-weight: 700;
  }}
  .page-item strong {{
    font-size: 15px;
    line-height: 1.35;
  }}
  .preview {{
    padding: 18px;
    overflow: hidden;
  }}
  iframe {{
    width: 100%;
    height: 100%;
    border: 1px solid #C8D0DA;
    background: #FFFFFF;
  }}
  .right {{
    display: grid;
    grid-template-rows: auto 1fr;
    overflow: hidden;
  }}
  .tabs {{
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    border-bottom: 1px solid #DDE3EA;
  }}
  .tabs button {{
    border: 0;
    padding: 14px 8px;
    background: #FFFFFF;
    color: #061B3A;
    font-weight: 700;
    cursor: pointer;
  }}
  .tabs button.active {{
    color: #0099D8;
    border-bottom: 3px solid #0099D8;
  }}
  .panel {{
    padding: 16px;
    overflow: auto;
  }}
  .panel-card {{
    margin-bottom: 12px;
    padding: 14px;
    border: 1px solid #DDE3EA;
    border-radius: 6px;
    background: #FAFBFC;
  }}
  .panel-card h3 {{
    margin: 0 0 10px;
    font-size: 15px;
  }}
  .panel-card p {{
    margin: 0 0 8px;
    color: #334155;
    font-size: 14px;
    line-height: 1.45;
  }}
</style>
</head>
<body>
<header>
  <h1>在线PPT生成与审校工作台 · {escape(project_name)}</h1>
  <button type="button" onclick="downloadWorkflowState()">导出审校状态</button>
</header>
<div class="workspace">
  <aside class="left">{page_items}</aside>
  <main class="preview"><iframe id="slidePreview" title="PPT页面预览" src="{escape(first_src)}"></iframe></main>
  <section class="right">
    <div class="tabs">
      <button class="active" type="button" onclick="showTab('assessment')">资料评估</button>
      <button type="button" onclick="showTab('comments')">评论</button>
      <button type="button" onclick="showTab('proposals')">修改建议</button>
    </div>
    <div id="assessment" class="panel">{assessment_items}</div>
    <div id="comments" class="panel" hidden>{comment_items}</div>
    <div id="proposals" class="panel" hidden>{proposal_items}</div>
  </section>
</div>
<script id="workflowState" type="application/json">{escape(state_json)}</script>
<script>
const workflowState = JSON.parse(document.getElementById("workflowState").textContent);

function selectPage(pageId) {{
  const page = workflowState.pages.find((item) => item.page_id === pageId);
  if (page) document.getElementById("slidePreview").src = page.html_path;
}}

function showTab(tabId) {{
  for (const id of ["assessment", "comments", "proposals"]) {{
    document.getElementById(id).hidden = id !== tabId;
  }}
  document.querySelectorAll(".tabs button").forEach((button) => button.classList.remove("active"));
  event.currentTarget.classList.add("active");
}}

function downloadWorkflowState() {{
  const blob = new Blob([JSON.stringify(workflowState, null, 2)], {{ type: "application/json" }});
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = "online-ppt-workflow-state.json";
  link.click();
  URL.revokeObjectURL(url);
}}
</script>
</body>
</html>
"""
