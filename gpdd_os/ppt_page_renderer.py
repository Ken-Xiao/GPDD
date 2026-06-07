from __future__ import annotations

from html import escape
from pathlib import Path

from gpdd_os.report_models import PageRenderSnapshot, SlidePage


def render_slide_page(page: SlidePage, project_name: str) -> str:
    """Return a complete standalone HTML document for one 16:9 PPT page."""
    assessment = page.assessment
    assessment_status = assessment.assessment_status if assessment else "manual_review_required"
    recommendation = assessment.recommendation if assessment else "需人工判断"
    modules_html = "\n".join(_render_module(module) for module in page.modules)

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<title>{escape(project_name)} - {escape(page.page_id)}</title>
<style>
  :root {{
    --rsm-blue: #0099D8;
    --rsm-navy: #061B3A;
    --rsm-gray: #6A6F76;
    --rsm-soft: #F3F3F3;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    min-height: 100vh;
    display: grid;
    place-items: center;
    background: #DDE2E8;
    font-family: "Noto Sans SC", "Microsoft YaHei", Arial, sans-serif;
    color: var(--rsm-navy);
  }}
  .slide {{
    position: relative;
    width: 1920px;
    height: 1080px;
    overflow: hidden;
    background: #FFFFFF;
    padding: 76px 92px 68px;
  }}
  .topline {{
    position: absolute;
    top: 0;
    left: 0;
    width: 100%;
    height: 18px;
    background: var(--rsm-blue);
  }}
  .brand {{
    position: absolute;
    right: 92px;
    top: 50px;
    font-size: 34px;
    font-weight: 700;
    color: var(--rsm-blue);
    letter-spacing: 0;
  }}
  .project {{
    margin: 0 0 24px;
    font-size: 26px;
    color: var(--rsm-gray);
  }}
  h1 {{
    max-width: 1420px;
    margin: 0;
    font-size: 50px;
    line-height: 1.24;
    font-weight: 700;
    letter-spacing: 0;
  }}
  .takeaway {{
    margin-top: 38px;
    padding: 24px 30px;
    border-left: 10px solid var(--rsm-blue);
    background: var(--rsm-soft);
    font-size: 28px;
    line-height: 1.45;
  }}
  .content-grid {{
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 28px;
    margin-top: 36px;
  }}
  .module {{
    min-height: 210px;
    border: 1px solid #D7DDE5;
    border-radius: 8px;
    padding: 26px 28px;
    background: #FFFFFF;
  }}
  .module h2 {{
    margin: 0 0 18px;
    color: var(--rsm-navy);
    font-size: 28px;
    line-height: 1.25;
    letter-spacing: 0;
  }}
  .module p {{
    margin: 0 0 12px;
    color: #27364A;
    font-size: 24px;
    line-height: 1.42;
  }}
  .badge {{
    position: absolute;
    left: 92px;
    bottom: 68px;
    padding: 12px 18px;
    border-radius: 6px;
    background: rgba(0, 153, 216, 0.12);
    color: var(--rsm-navy);
    font-size: 20px;
  }}
  .source {{
    position: absolute;
    right: 92px;
    bottom: 72px;
    color: var(--rsm-gray);
    font-size: 20px;
  }}
  .page-no {{
    position: absolute;
    right: 92px;
    bottom: 34px;
    color: var(--rsm-blue);
    font-size: 18px;
  }}
</style>
</head>
<body>
<main class="slide">
  <div class="topline"></div>
  <div class="brand">RSM</div>
  <p class="project">{escape(project_name)} · {escape(page.section_id)}</p>
  <h1>{escape(page.title)}</h1>
  <section class="takeaway">{escape(recommendation)}</section>
  <section class="content-grid">
    {modules_html}
  </section>
  <div class="badge">资料评估：{escape(assessment_status)}</div>
  <div class="source">数据来源：项目资料室 · RSM 整理</div>
  <div class="page-no">{escape(page.page_id)}</div>
</main>
</body>
</html>
"""


def write_slide_page(page: SlidePage, output_dir: Path, project_name: str) -> PageRenderSnapshot:
    """Write the page HTML to output_dir/page_id/index.html and return a render snapshot."""
    page_dir = output_dir / page.page_id
    page_dir.mkdir(parents=True, exist_ok=True)
    html_path = page_dir / "index.html"
    html_path.write_text(render_slide_page(page, project_name), encoding="utf-8")
    return PageRenderSnapshot(page_id=page.page_id, html_path=str(html_path), render_status="rendered")


def _render_module(module) -> str:
    content_html = "\n".join(f"<p>{escape(item)}</p>" for item in module.content)
    if not content_html:
        content_html = "<p>暂无可渲染内容</p>"
    return f"""<article class="module" data-module-id="{escape(module.module_id)}">
      <h2>{escape(module.title)}</h2>
      {content_html}
    </article>"""
