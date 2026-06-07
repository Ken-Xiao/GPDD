from __future__ import annotations

import html as html_module
import json
from pathlib import Path
from typing import Any


def _escape(text: str) -> str:
    return html_module.escape(text, quote=True)


def _read_json(path: Path) -> Any:
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def _render_pipeline_progress(pipeline_status: dict[str, str]) -> str:
    step_labels = {
        "scan": "资料盘点", "extract": "数据抽取", "calculate": "业绩复算",
        "validate": "数据验证", "findings": "发现生成", "templates": "模板抽取",
        "slides": "候选页生成", "workbench": "工作台", "export": "导出",
    }
    total = len(pipeline_status)
    completed = sum(1 for v in pipeline_status.values() if v == "completed")
    pct = int(completed / total * 100) if total > 0 else 0

    items = []
    for step, status in pipeline_status.items():
        color = {"completed": "#28a745", "in_progress": "#ffc107", "pending": "#6c757d"}.get(
            status.split(":")[0], "#dc3545")
        label = step_labels.get(step, step)
        status_text = {"completed": "已完成", "in_progress": "进行中", "pending": "待执行"}.get(
            status.split(":")[0], status)
        items.append(f'<div style="display:flex;align-items:center;gap:8px;padding:4px 0;">'
                     f'<span style="width:10px;height:10px;border-radius:50%;background:{color};display:inline-block;"></span>'
                     f'<span style="font-size:13px;flex:1;">{label}</span>'
                     f'<span style="font-size:11px;color:{color};">{status_text}</span></div>')

    return (f'<div style="margin-bottom:16px;">'
            f'<div style="background:#e9ecef;border-radius:6px;height:8px;margin-bottom:8px;">'
            f'<div style="background:#009CDE;height:8px;border-radius:6px;width:{pct}%;"></div></div>'
            f'<div style="font-size:12px;color:#666;margin-bottom:8px;">整体进度 {pct}% ({completed}/{total})</div>'
            + "\n".join(items) + '</div>')


def _render_inventory_tab(inventory: list[dict]) -> str:
    if not inventory:
        return '<p style="color:#999;">暂无资料盘点数据</p>'

    # Group by bucket
    buckets: dict[str, list[dict]] = {}
    for item in inventory:
        bucket = item.get("file_bucket", "其他")
        buckets.setdefault(bucket, []).append(item)

    parts = [f'<div style="margin-bottom:8px;font-size:13px;color:#666;">共 {len(inventory)} 个文件</div>']
    for bucket, files in buckets.items():
        parts.append(f'<div style="font-weight:600;color:#00153D;margin:12px 0 4px;font-size:14px;'
                     f'border-left:3px solid #009CDE;padding-left:8px;">{_escape(bucket)} ({len(files)})</div>')
        for f in files[:20]:  # Limit display
            name = f.get("file_name", f.get("relative_path", ""))
            size = f.get("size_bytes", 0)
            size_str = f"{size/1024:.0f}KB" if size > 1024 else f"{size}B"
            parts.append(f'<div style="font-size:12px;padding:2px 0 2px 16px;color:#555;">'
                         f'{_escape(name)} <span style="color:#999;">({size_str})</span></div>')
        if len(files) > 20:
            parts.append(f'<div style="font-size:11px;color:#999;padding-left:16px;">...还有 {len(files)-20} 个文件</div>')

    return "\n".join(parts)


def _render_findings_tab(findings: list[dict]) -> str:
    if not findings:
        return '<p style="color:#999;">暂无系统发现</p>'

    level_colors = {"高": "#dc3545", "中": "#ffc107", "低": "#28a745", "提示": "#17a2b8"}
    parts = [f'<div style="margin-bottom:8px;font-size:13px;color:#666;">共 {len(findings)} 条发现</div>']

    for f in findings:
        level = f.get("risk_level", "中")
        color = level_colors.get(level, "#6c757d")
        parts.append(
            f'<div style="border:1px solid #eee;border-radius:6px;padding:12px;margin:8px 0;">'
            f'<div style="display:flex;align-items:center;gap:8px;margin-bottom:6px;">'
            f'<span style="background:{color};color:#fff;padding:1px 8px;border-radius:3px;font-size:11px;">{level}</span>'
            f'<span style="font-weight:600;font-size:14px;">{_escape(f.get("title", ""))}</span></div>'
            f'<div style="font-size:12px;color:#555;margin-bottom:4px;">{_escape(f.get("basis", ""))}</div>'
            f'<div style="font-size:12px;color:#009CDE;">{_escape(f.get("recommendation", ""))}</div>'
            f'</div>'
        )
    return "\n".join(parts)


def _render_validation_tab(validation: list[dict]) -> str:
    if not validation:
        return '<p style="color:#28a745;font-size:14px;">数据验证通过，未发现异常</p>'

    parts = [f'<div style="margin-bottom:8px;font-size:13px;color:#666;">共 {len(validation)} 条验证问题</div>']
    for v in validation:
        parts.append(
            f'<div style="background:#fff3cd;border:1px solid #ffc107;border-radius:4px;padding:8px;margin:4px 0;font-size:12px;">'
            f'<strong>{_escape(v.get("entity_name", ""))}</strong> — '
            f'{_escape(v.get("message", ""))}</div>'
        )
    return "\n".join(parts)


def generate_unified_workbench(project_dir: Path) -> str:
    project = _read_json(project_dir / "project.json") or {}
    project_name = project.get("project_name", "GPDD 项目")
    pipeline_status = project.get("pipeline_status", {})

    inventory = _read_json(project_dir / "inventory" / "file_inventory.json") or []
    findings = _read_json(project_dir / "findings" / "findings.json") or []
    validation = _read_json(project_dir / "calculations" / "validation_report.json") or []
    slide_drafts = _read_json(project_dir / "review" / "slide_drafts.json") or []

    # Stats
    total_files = len(inventory)
    total_findings = len(findings)
    total_validation = len(validation)
    total_slides = len(slide_drafts)
    pending_slides = sum(1 for d in slide_drafts if d.get("review_status") == "待审核")

    # Bucket distribution
    bucket_counts: dict[str, int] = {}
    for item in inventory:
        b = item.get("file_bucket", "其他")
        bucket_counts[b] = bucket_counts.get(b, 0) + 1

    pipeline_html = _render_pipeline_progress(pipeline_status)
    inventory_html = _render_inventory_tab(inventory)
    findings_html = _render_findings_tab(findings)
    validation_html = _render_validation_tab(validation)

    drafts_json = json.dumps(slide_drafts, ensure_ascii=False)

    return f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<title>{_escape(project_name)} — GPDD 作业系统</title>
<style>
:root {{ color-scheme: light; }}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
body {{ font-family: 'Noto Sans SC', 'Microsoft YaHei', sans-serif; background: #f5f6fa; color: #333; }}
.header {{ background: #00153D; color: #fff; padding: 0 24px; height: 48px; display: flex; align-items: center; justify-content: space-between; }}
.header h1 {{ font-size: 16px; font-weight: 600; }}
.header .badge {{ background: #009CDE; padding: 2px 10px; border-radius: 10px; font-size: 11px; }}
.layout {{ display: flex; height: calc(100vh - 48px); }}
.sidebar {{ width: 200px; background: #1e293b; padding: 12px 0; flex-shrink: 0; }}
.sidebar .nav-item {{
  padding: 10px 20px; color: #94a3b8; font-size: 13px; cursor: pointer;
  border-left: 3px solid transparent; transition: all 0.15s;
}}
.sidebar .nav-item:hover {{ background: rgba(255,255,255,0.05); color: #e2e8f0; }}
.sidebar .nav-item.active {{ background: rgba(255,255,255,0.1); color: #fff; border-left-color: #009CDE; }}
.main {{ flex: 1; overflow-y: auto; padding: 24px; }}
.tab-content {{ display: none; }}
.tab-content.active {{ display: block; }}
.stat-cards {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 12px; margin-bottom: 20px; }}
.stat-card {{
  background: #fff; border-radius: 8px; padding: 16px; border: 1px solid #e2e8f0;
}}
.stat-card .label {{ font-size: 12px; color: #64748b; margin-bottom: 4px; }}
.stat-card .value {{ font-size: 24px; font-weight: 700; color: #00153D; }}
.section-title {{ font-size: 16px; font-weight: 600; color: #00153D; margin: 20px 0 12px; }}
/* Review tab: 3-panel layout */
.review-container {{ display: flex; height: calc(100vh - 120px); gap: 12px; }}
.review-left {{ width: 240px; background: #fff; border-radius: 8px; border: 1px solid #e2e8f0; overflow-y: auto; flex-shrink: 0; }}
.review-center {{ flex: 1; overflow-y: auto; }}
.review-right {{ width: 280px; background: #fff; border-radius: 8px; border: 1px solid #e2e8f0; overflow-y: auto; padding: 12px; flex-shrink: 0; }}
.review-right h4 {{ color: #00153D; font-size: 13px; margin: 10px 0 4px; border-bottom: 1px solid #eee; padding-bottom: 3px; }}
.slide-item {{
  padding: 8px 12px; font-size: 12px; cursor: pointer; border-bottom: 1px solid #f1f5f9;
}}
.slide-item:hover {{ background: #f0f4ff; }}
.slide-item.active {{ background: #e3f2fd; border-left: 3px solid #009CDE; }}
.btn {{ padding: 5px 12px; border: none; border-radius: 4px; cursor: pointer; font-size: 11px; margin: 3px 2px; }}
.btn-g {{ background: #28a745; color: #fff; }}
.btn-y {{ background: #6c757d; color: #fff; }}
.btn-r {{ background: #dc3545; color: #fff; }}
.btn-o {{ background: #ffc107; color: #333; }}
.btn-b {{ background: #009CDE; color: #fff; }}
</style>
</head>
<body>

<div class="header">
  <h1>GPDD 作业系统 — {_escape(project_name)}</h1>
  <span class="badge">{_escape(project.get("status", ""))}</span>
</div>

<div class="layout">
  <div class="sidebar">
    <div class="nav-item active" onclick="switchTab('overview')">项目概览</div>
    <div class="nav-item" onclick="switchTab('inventory')">资料室</div>
    <div class="nav-item" onclick="switchTab('validation')">数据验证</div>
    <div class="nav-item" onclick="switchTab('findings')">发现清单</div>
    <div class="nav-item" onclick="switchTab('review')">PPT审核</div>
  </div>

  <div class="main">
    <!-- 项目概览 -->
    <div class="tab-content active" id="tab-overview">
      <div class="stat-cards">
        <div class="stat-card"><div class="label">资料文件</div><div class="value">{total_files}</div></div>
        <div class="stat-card"><div class="label">系统发现</div><div class="value">{total_findings}</div></div>
        <div class="stat-card"><div class="label">验证问题</div><div class="value">{total_validation}</div></div>
        <div class="stat-card"><div class="label">候选报告页</div><div class="value">{total_slides}</div></div>
        <div class="stat-card"><div class="label">待审核页</div><div class="value">{pending_slides}</div></div>
      </div>
      <div class="section-title">工作流进度</div>
      <div style="background:#fff;border-radius:8px;padding:16px;border:1px solid #e2e8f0;">
        {pipeline_html}
      </div>
      <div class="section-title">资料分布</div>
      <div style="background:#fff;border-radius:8px;padding:16px;border:1px solid #e2e8f0;">
        {"".join(f'<div style="display:flex;justify-content:space-between;padding:3px 0;font-size:13px;"><span>{_escape(k)}</span><span style="color:#00153D;font-weight:600;">{v}</span></div>' for k, v in bucket_counts.items())}
      </div>
    </div>

    <!-- 资料室 -->
    <div class="tab-content" id="tab-inventory">
      <div class="section-title">资料室</div>
      <div style="background:#fff;border-radius:8px;padding:16px;border:1px solid #e2e8f0;">
        {inventory_html}
      </div>
    </div>

    <!-- 数据验证 -->
    <div class="tab-content" id="tab-validation">
      <div class="section-title">数据验证报告</div>
      <div style="background:#fff;border-radius:8px;padding:16px;border:1px solid #e2e8f0;">
        {validation_html}
      </div>
    </div>

    <!-- 发现清单 -->
    <div class="tab-content" id="tab-findings">
      <div class="section-title">系统发现清单</div>
      {findings_html}
    </div>

    <!-- PPT审核 -->
    <div class="tab-content" id="tab-review">
      <div class="review-container">
        <div class="review-left" id="r-slide-list"></div>
        <div class="review-center" id="r-preview">
          <p style="text-align:center;color:#999;margin-top:80px;">请从左侧选择页面</p>
        </div>
        <div class="review-right" id="r-panel">
          <p style="color:#999;font-size:12px;">选择页面后显示审核信息</p>
        </div>
      </div>
    </div>
  </div>
</div>

<script>
// Tab switching
function switchTab(tabId) {{
  document.querySelectorAll('.tab-content').forEach(el => el.classList.remove('active'));
  document.querySelectorAll('.nav-item').forEach(el => el.classList.remove('active'));
  document.getElementById('tab-' + tabId).classList.add('active');
  event.target.classList.add('active');
}}

// PPT Review logic
const slideDrafts = {drafts_json};
const reviewResults = {{}};
let currentSlide = null;

function buildSlideList() {{
  const list = document.getElementById('r-slide-list');
  const sections = {{}};
  slideDrafts.forEach(d => {{
    if (!sections[d.section_id]) sections[d.section_id] = [];
    sections[d.section_id].push(d);
  }});
  let html = '';
  for (const [sec, drafts] of Object.entries(sections)) {{
    html += '<div style="font-weight:600;color:#00153D;padding:8px 12px;font-size:12px;border-left:3px solid #009CDE;margin-top:4px;">' + sec + ' (' + drafts.length + ')</div>';
    drafts.forEach(d => {{
      const color = reviewResults[d.slide_id] ? (reviewResults[d.slide_id].include_in_final ? '#28a745' : '#dc3545') : '#6c757d';
      html += '<div class="slide-item" data-sid="' + d.slide_id + '" onclick="selectSlide(\\''+d.slide_id+'\\')"><span style="color:'+color+';">&#9679;</span> ' + d.title + '</div>';
    }});
  }}
  list.innerHTML = html;
}}

function selectSlide(sid) {{
  currentSlide = slideDrafts.find(d => d.slide_id === sid);
  if (!currentSlide) return;
  document.querySelectorAll('.slide-item').forEach(el => el.classList.remove('active'));
  const el = document.querySelector('[data-sid="'+sid+'"]');
  if (el) el.classList.add('active');

  // Preview
  let tableHtml = '';
  (currentSlide.tables||[]).forEach(table => {{
    tableHtml += '<table style="border-collapse:collapse;width:100%;font-size:12px;margin:8px 0;">';
    table.forEach((row,i) => {{
      const tag = i===0?'th':'td';
      const bg = i===0?'background:#00153D;color:#fff;':'';
      tableHtml += '<tr>'+row.map(c=>'<'+tag+' style="border:1px solid #ccc;padding:4px 8px;'+bg+'">'+c+'</'+tag+'>').join('')+'</tr>';
    }});
    tableHtml += '</table>';
  }});

  document.getElementById('r-preview').innerHTML =
    '<div style="background:#fff;border:1px solid #ddd;border-radius:6px;padding:32px 40px;margin:12px auto;max-width:700px;min-height:380px;">' +
    '<div style="border-bottom:3px solid #009CDE;padding-bottom:8px;margin-bottom:16px;"><h2 style="color:#00153D;margin:0;font-size:20px;">' + currentSlide.title + '</h2></div>' +
    (currentSlide.body_blocks||[]).map(b => '<p style="font-size:14px;line-height:1.6;color:#333;">'+b+'</p>').join('') +
    tableHtml +
    ((currentSlide.findings||[]).length > 0 ? '<div style="margin-top:12px;">'+(currentSlide.findings||[]).map(f=>'<span style="display:inline-block;background:#FFF3CD;color:#856404;padding:2px 8px;border-radius:3px;font-size:11px;margin:2px;">'+f+'</span>').join('')+'</div>' : '') +
    '</div>';

  // Panel
  const existing = reviewResults[sid] || {{}};
  document.getElementById('r-panel').innerHTML =
    '<h4>生成理由</h4><div style="font-size:12px;color:#555;">'+(currentSlide.generation_reason||'系统生成')+'</div>' +
    '<h4>证据来源</h4>' + ((currentSlide.evidence_refs||[]).length>0 ? (currentSlide.evidence_refs||[]).map(e=>'<div style="background:#f8f9fa;padding:3px 6px;border-radius:3px;margin:2px 0;font-size:11px;">'+e+'</div>').join('') : '<div style="font-size:11px;color:#999;">无</div>') +
    '<h4>关联发现</h4>' + ((currentSlide.findings||[]).length>0 ? (currentSlide.findings||[]).map(f=>'<div style="background:#f8d7da;padding:3px 6px;border-radius:3px;margin:2px 0;font-size:11px;color:#721c24;">'+f+'</div>').join('') : '<div style="font-size:11px;color:#999;">无</div>') +
    ((currentSlide.missing_inputs||[]).length>0 ? '<h4>缺失资料</h4>'+(currentSlide.missing_inputs||[]).map(m=>'<div style="background:#fff3cd;padding:3px 6px;border-radius:3px;margin:2px 0;font-size:11px;color:#856404;">'+m+'</div>').join('') : '') +
    '<h4>系统建议</h4><div style="font-size:12px;font-weight:600;">'+(currentSlide.suggested_decision||'')+'</div>' +
    '<h4>审核意见</h4><textarea id="rc" style="width:100%;height:50px;border:1px solid #ccc;border-radius:4px;padding:4px;font-size:12px;resize:vertical;" placeholder="输入审核意见...">'+(existing.comment||'')+'</textarea>' +
    '<h4>审核操作</h4>' +
    '<button class="btn btn-g" onclick="doReview(\\'加入最终报告\\',true)">加入最终报告</button>' +
    '<button class="btn btn-y" onclick="doReview(\\'仅保留底稿\\',false)">仅保留底稿</button>' +
    '<button class="btn btn-r" onclick="doReview(\\'退回重写\\',false)">退回重写</button>' +
    '<button class="btn btn-o" onclick="doReview(\\'要求补资料\\',false)">要求补资料</button>' +
    '<hr style="margin:12px 0;"><button class="btn btn-b" onclick="exportResults()">导出审核结果</button>';
}}

function doReview(decision, include) {{
  if (!currentSlide) return;
  reviewResults[currentSlide.slide_id] = {{
    slide_id: currentSlide.slide_id, decision, include_in_final: include,
    comment: document.getElementById('rc').value,
    reviewed_at: new Date().toISOString()
  }};
  buildSlideList();
  alert(decision + ' — ' + currentSlide.slide_id);
}}

function exportResults() {{
  const data = JSON.stringify({{
    project: '{_escape(project_name)}',
    reviews: Object.values(reviewResults),
    manifest: slideDrafts.filter(d=>reviewResults[d.slide_id]&&reviewResults[d.slide_id].include_in_final).map(d=>({{slide_id:d.slide_id,title:d.title,section:d.section_id}})),
    exported_at: new Date().toISOString()
  }}, null, 2);
  const blob = new Blob([data], {{type:'application/json'}});
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = 'review_results.json';
  a.click();
}}

buildSlideList();
</script>
</body>
</html>'''
