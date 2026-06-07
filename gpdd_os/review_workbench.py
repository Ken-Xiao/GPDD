from __future__ import annotations

import html
import json
from dataclasses import asdict
from typing import Any

from gpdd_os.review_models import SlideDraft, VisualTheme


def _escape(text: str) -> str:
    return html.escape(text, quote=True)


def generate_review_html(
    project_name: str,
    theme: VisualTheme,
    drafts: list[SlideDraft],
) -> str:
    primary_color = "00153D"
    accent_color = "009CDE"
    if theme.palette:
        keys = list(theme.palette.keys())
        vals = list(theme.palette.values())
        primary_color = theme.palette.get("深蓝", vals[0] if vals else "333333")
        accent_color = theme.palette.get("亮蓝", vals[1] if len(vals) > 1 else "009CDE")

    font_family = theme.primary_font or "Microsoft YaHei"

    # Group drafts by section
    sections: dict[str, list[SlideDraft]] = {}
    for d in drafts:
        sections.setdefault(d.section_id, []).append(d)

    # Build left panel: slide list
    slide_list_items = []
    for section, section_drafts in sections.items():
        slide_list_items.append(
            f'<div class="section-header" style="font-weight:bold;color:#{primary_color};'
            f'padding:8px 12px;margin-top:8px;font-size:13px;border-left:3px solid #{accent_color};">'
            f'{_escape(section)} ({len(section_drafts)})</div>'
        )
        for d in section_drafts:
            status_color = {"待审核": "#6c757d", "已通过": "#28a745", "已驳回": "#dc3545"}.get(d.review_status, "#6c757d")
            slide_list_items.append(
                f'<div class="slide-item" data-slide-id="{d.slide_id}" '
                f'onclick="selectSlide(\'{d.slide_id}\')" '
                f'style="padding:6px 12px 6px 20px;cursor:pointer;font-size:12px;'
                f'border-bottom:1px solid #eee;" '
                f'onmouseover="this.style.background=\'#f0f4ff\'" '
                f'onmouseout="this.style.background=\'#fff\'">'
                f'<span style="color:{status_color};">&#9679;</span> '
                f'{_escape(d.title)}'
                f'<span style="float:right;font-size:10px;color:#999;">{d.slide_id}</span>'
                f'</div>'
            )
    slide_list_html = "\n".join(slide_list_items)

    # Build slide data JSON for JS
    drafts_json = json.dumps([asdict(d) for d in drafts], ensure_ascii=False)

    total = len(drafts)
    pending = sum(1 for d in drafts if d.review_status == "待审核")

    html_content = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<title>{_escape(project_name)} - PPT审核工作台</title>
<style>
:root {{ color-scheme: light; }}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
body {{ font-family: '{font_family}', 'Microsoft YaHei', sans-serif; background: #f5f6fa; }}
.header {{
  background: #{primary_color}; color: #fff; padding: 12px 24px;
  display: flex; align-items: center; justify-content: space-between;
}}
.header h1 {{ font-size: 18px; font-weight: 600; }}
.header .stats {{ font-size: 12px; opacity: 0.8; }}
.container {{ display: flex; height: calc(100vh - 48px); }}
.left-panel {{
  width: 280px; background: #fff; border-right: 1px solid #ddd;
  overflow-y: auto; flex-shrink: 0;
}}
.center-panel {{
  flex: 1; overflow-y: auto; padding: 16px; background: #e8ecf1;
}}
.right-panel {{
  width: 320px; background: #fff; border-left: 1px solid #ddd;
  overflow-y: auto; padding: 16px; flex-shrink: 0;
}}
.right-panel h3 {{
  color: #{primary_color}; font-size: 14px; margin: 12px 0 6px;
  border-bottom: 1px solid #eee; padding-bottom: 4px;
}}
.right-panel .info-block {{ font-size: 12px; color: #555; margin-bottom: 4px; }}
.right-panel .evidence-item {{
  background: #f8f9fa; padding: 4px 8px; border-radius: 3px;
  margin: 2px 0; font-size: 11px;
}}
.right-panel .missing-item {{
  background: #fff3cd; padding: 4px 8px; border-radius: 3px;
  margin: 2px 0; font-size: 11px; color: #856404;
}}
.right-panel .finding-item {{
  background: #f8d7da; padding: 4px 8px; border-radius: 3px;
  margin: 2px 0; font-size: 11px; color: #721c24;
}}
.btn {{
  padding: 6px 14px; border: none; border-radius: 4px;
  cursor: pointer; font-size: 12px; margin: 4px 2px;
}}
.btn-approve {{ background: #28a745; color: #fff; }}
.btn-draft {{ background: #6c757d; color: #fff; }}
.btn-reject {{ background: #dc3545; color: #fff; }}
.btn-supplement {{ background: #ffc107; color: #333; }}
.btn-export {{ background: #{accent_color}; color: #fff; }}
textarea {{
  width: 100%; height: 60px; border: 1px solid #ccc;
  border-radius: 4px; padding: 6px; font-size: 12px; resize: vertical;
}}
.slide-item.active {{
  background: #e3f2fd !important; border-left: 3px solid #{accent_color};
}}
</style>
</head>
<body>

<div class="header">
  <h1>PPT审核工作台 &mdash; {_escape(project_name)}</h1>
  <div class="stats" id="header-stats">共 {total} 页 | 待审核 {pending} 页</div>
</div>

<div class="container">
  <div class="left-panel" id="slide-list">
    {slide_list_html}
  </div>

  <div class="center-panel" id="slide-preview">
    <p style="text-align:center;color:#999;margin-top:100px;">请从左侧选择页面</p>
  </div>

  <div class="right-panel" id="review-panel">
    <p style="color:#999;font-size:13px;">选择页面后显示审核信息</p>
  </div>
</div>

<script>
const slideDrafts = {drafts_json};
const reviewResults = {{}};
let currentSlideId = null;

function selectSlide(slideId) {{
  currentSlideId = slideId;
  const draft = slideDrafts.find(d => d.slide_id === slideId);
  if (!draft) return;

  document.querySelectorAll('.slide-item').forEach(el => el.classList.remove('active'));
  const activeEl = document.querySelector('[data-slide-id="' + slideId + '"]');
  if (activeEl) activeEl.classList.add('active');

  renderPreview(draft);
  renderReviewPanel(draft);
}}

function renderPreview(draft) {{
  const preview = document.getElementById('slide-preview');
  let tableHtml = '';
  if (draft.tables) {{
    for (const table of draft.tables) {{
      tableHtml += '<table style="border-collapse:collapse;width:100%;font-size:12px;margin:8px 0;">';
      table.forEach((row, idx) => {{
        const tag = idx === 0 ? 'th' : 'td';
        const bg = idx === 0 ? 'background:#{primary_color};color:#fff;' : '';
        tableHtml += '<tr>' + row.map(cell =>
          '<' + tag + ' style="border:1px solid #ccc;padding:4px 8px;' + bg + '">' + cell + '</' + tag + '>'
        ).join('') + '</tr>';
      }});
      tableHtml += '</table>';
    }}
  }}

  let findingsHtml = '';
  if (draft.findings && draft.findings.length > 0) {{
    findingsHtml = '<div style="margin-top:12px;">' +
      draft.findings.map(f =>
        '<span style="display:inline-block;background:#FFF3CD;color:#856404;' +
        'padding:2px 8px;border-radius:3px;font-size:11px;margin:2px 4px;">' + f + '</span>'
      ).join('') + '</div>';
  }}

  preview.innerHTML =
    '<div style="background:#fff;border:1px solid #ddd;border-radius:4px;' +
    'padding:32px 40px;margin:16px auto;max-width:720px;min-height:400px;' +
    "font-family:'{font_family}',sans-serif;position:relative;" + '">' +
    '<div style="border-bottom:3px solid #{accent_color};padding-bottom:8px;margin-bottom:16px;">' +
    '<h2 style="color:#{primary_color};margin:0;font-size:22px;">' + draft.title + '</h2>' +
    (draft.subtitle ? '<p style="color:#666;margin:4px 0 0;font-size:14px;">' + draft.subtitle + '</p>' : '') +
    '</div>' +
    draft.body_blocks.map(b => '<p style="color:#333;font-size:14px;line-height:1.6;">' + b + '</p>').join('') +
    tableHtml + findingsHtml +
    '<div style="position:absolute;bottom:8px;right:16px;font-size:10px;color:#999;">' +
    draft.slide_id + ' | ' + draft.layout_id + ' | ' + draft.content_template_id +
    '</div></div>';
}}

function renderReviewPanel(draft) {{
  const panel = document.getElementById('review-panel');
  const existing = reviewResults[draft.slide_id] || {{}};

  let evidenceHtml = draft.evidence_refs.length > 0
    ? draft.evidence_refs.map(e => '<div class="evidence-item">' + e + '</div>').join('')
    : '<div class="info-block">无证据引用</div>';

  let missingHtml = draft.missing_inputs.length > 0
    ? '<h3>缺失资料</h3>' + draft.missing_inputs.map(m =>
        '<div class="missing-item">缺失: ' + m + '</div>').join('')
    : '';

  let findingsHtml = draft.findings.length > 0
    ? draft.findings.map(f => '<div class="finding-item">' + f + '</div>').join('')
    : '<div class="info-block">无关联风险发现</div>';

  panel.innerHTML =
    '<h3>生成理由</h3>' +
    '<div class="info-block">' + (draft.generation_reason || '系统自动生成') + '</div>' +
    '<h3>证据来源</h3>' + evidenceHtml +
    '<h3>关联风险发现</h3>' + findingsHtml +
    missingHtml +
    '<h3>系统建议</h3>' +
    '<div class="info-block" style="font-weight:bold;">' + draft.suggested_decision + '</div>' +
    '<h3>审核意见</h3>' +
    '<textarea id="review-comment" placeholder="输入审核意见...">' + (existing.comment || '') + '</textarea>' +
    '<h3>审核操作</h3>' +
    '<div>' +
    '<button class="btn btn-approve" onclick="submitReview(\'加入最终报告\', true)">加入最终报告</button>' +
    '<button class="btn btn-draft" onclick="submitReview(\'仅保留底稿\', false)">仅保留底稿</button>' +
    '<button class="btn btn-reject" onclick="submitReview(\'退回重写\', false)">退回重写</button>' +
    '<button class="btn btn-supplement" onclick="submitReview(\'要求补资料\', false)">要求补资料</button>' +
    '</div>' +
    '<hr style="margin:16px 0;">' +
    '<button class="btn btn-export" onclick="exportReviewResults()">导出审核结果 JSON</button>';
}}

function submitReview(decision, includeInFinal) {{
  if (!currentSlideId) return;
  const comment = document.getElementById('review-comment').value;
  reviewResults[currentSlideId] = {{
    slide_id: currentSlideId,
    decision: decision,
    include_in_final: includeInFinal,
    comment: comment,
    reviewed_at: new Date().toISOString(),
  }};

  const el = document.querySelector('[data-slide-id="' + currentSlideId + '"] span');
  if (el) {{
    el.style.color = includeInFinal ? '#28a745' : '#dc3545';
  }}

  const total = slideDrafts.length;
  const reviewed = Object.keys(reviewResults).length;
  const approved = Object.values(reviewResults).filter(r => r.include_in_final).length;
  document.getElementById('header-stats').textContent =
    '共 ' + total + ' 页 | 已审核 ' + reviewed + ' 页 | 纳入终稿 ' + approved + ' 页';

  alert(decision + ' — ' + currentSlideId);
}}

function exportReviewResults() {{
  const data = JSON.stringify({{
    project: '{_escape(project_name)}',
    reviews: Object.values(reviewResults),
    manifest: slideDrafts
      .filter(d => reviewResults[d.slide_id] && reviewResults[d.slide_id].include_in_final)
      .map(d => ({{ slide_id: d.slide_id, title: d.title, section: d.section_id }})),
    exported_at: new Date().toISOString(),
  }}, null, 2);

  const blob = new Blob([data], {{ type: 'application/json' }});
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = 'review_results.json';
  a.click();
  URL.revokeObjectURL(url);
}}

if (slideDrafts.length > 0) {{
  selectSlide(slideDrafts[0].slide_id);
}}
</script>
</body>
</html>'''

    return html_content
