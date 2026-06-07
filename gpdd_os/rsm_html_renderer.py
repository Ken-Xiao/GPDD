"""
RSM-style 16:9 HTML slide renderer with layout-specific templates.

Dispatches to the appropriate render function based on slide.layout:
  - cover: title page with project metadata
  - toc: table of contents
  - summary: executive summary with key numbers
  - table: tabular data with header row
  - finding_grid: risk finding cards in 2x2 grid
  - content: text-heavy slide with bullets
  - image_text: image placeholder + bullets
  - appendix: dense table for appendix
"""
from __future__ import annotations

from html import escape
from pathlib import Path


# RSM brand color palette
COLORS = {
    "blue": "#0099D8",
    "navy": "#061B3A",
    "green": "#00A651",
    "gray_dark": "#4D4D4D",
    "gray_light": "#F3F3F3",
    "gray_border": "#E0E0E0",
    "amber": "#FF9800",
    "amber_bg": "#FFF3CD",
    "red": "#D32F2F",
    "red_bg": "#FFEBEE",
    "white": "#FFFFFF",
}


def _shared_css() -> str:
    """Shared CSS for all slide layouts."""
    return f"""
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  body {{
    margin: 0; padding: 0; display: flex; align-items: center; justify-content: center;
    min-height: 100vh; background: #DDE2E8;
    font-family: "Noto Sans SC", "Microsoft YaHei", Arial, sans-serif;
  }}
  .slide {{
    position: relative; width: 1920px; height: 1080px; overflow: hidden;
    background: {COLORS['white']};
  }}
  /* RSM brand top bar: three thin colored strips */
  .topline {{
    position: absolute; top: 0; left: 0; width: 100%; height: 12px; display: flex; z-index: 100;
  }}
  .topline-gray {{ flex: 1; background: {COLORS['gray_dark']}; height: 4px; }}
  .topline-green {{ flex: 1; background: {COLORS['green']}; height: 4px; }}
  .topline-blue {{ flex: 1; background: {COLORS['blue']}; height: 4px; }}

  /* Title area with blue background */
  .title-area {{
    position: absolute; top: 12px; left: 0; width: 100%;
    background: {COLORS['blue']}; padding: 32px 60px; z-index: 50;
  }}
  .title-container {{ display: flex; align-items: flex-start; justify-content: space-between; }}
  .title-text {{ color: white; font-size: 36px; font-weight: 700; line-height: 1.3; max-width: 1400px; flex: 1; }}
  .section-pill {{
    background: rgba(255,255,255,0.25); color: white; padding: 8px 16px;
    border-radius: 20px; font-size: 14px; white-space: nowrap; margin-left: 20px; margin-top: 6px;
  }}

  /* Takeaway/conclusion bar */
  .takeaway-bar {{
    position: absolute; top: 148px; left: 0; width: 100%;
    background: {COLORS['gray_light']}; padding: 20px 60px;
    border-left: 6px solid {COLORS['green']};
    border-bottom: 1px solid {COLORS['gray_border']};
    font-size: 20px; color: {COLORS['navy']}; line-height: 1.5; z-index: 40;
    font-weight: 500;
  }}

  /* Main content area */
  .content {{
    position: absolute; top: 220px; left: 60px; right: 60px; bottom: 100px;
    overflow: hidden;
  }}

  /* Footer */
  .source-note {{
    position: absolute; bottom: 32px; left: 60px;
    font-size: 13px; color: #999999; max-width: 800px;
  }}
  .page-number {{ position: absolute; bottom: 32px; right: 60px; font-size: 14px; color: #666666; }}
  .rsm-watermark {{
    position: absolute; bottom: 32px; right: 200px;
    font-size: 18px; color: #CCCCCC; font-weight: 600; letter-spacing: 0.1em;
  }}
  .placeholder-banner {{
    position: absolute; top: 130px; right: 60px;
    background: {COLORS['amber_bg']}; color: #B26A00;
    padding: 6px 14px; border-radius: 12px; font-size: 12px; font-weight: 500;
    border: 1px solid {COLORS['amber']};
    z-index: 60;
  }}
"""


def _render_shell(slide: dict, project_name: str, body_html: str, extra_css: str = "") -> str:
    """Wrap body_html with the standard slide shell (topbar, title, takeaway, footer)."""
    slide_id = escape(str(slide.get("slide_id", "")))
    title = escape(str(slide.get("title", "")))
    takeaway = escape(str(slide.get("takeaway", "")))
    section_name = escape(str(slide.get("section_name", "")))
    source_note = escape(str(slide.get("source_note", "")))
    page_part = str(slide.get("page_part", 1))
    has_data = slide.get("has_data", True)

    placeholder_banner = '' if has_data else f'<div class="placeholder-banner">待补充</div>'

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<title>{escape(project_name)} - {slide_id}</title>
<style>{_shared_css()}{extra_css}</style>
</head>
<body>
<main class="slide">
  <div class="topline">
    <div class="topline-gray"></div>
    <div class="topline-green"></div>
    <div class="topline-blue"></div>
  </div>
  <div class="title-area">
    <div class="title-container">
      <div class="title-text">{title}</div>
      <div class="section-pill">{section_name}</div>
    </div>
  </div>
  {placeholder_banner}
  <div class="takeaway-bar">{takeaway}</div>
  <div class="content">{body_html}</div>
  <div class="source-note">{source_note}</div>
  <div class="rsm-watermark">RSM</div>
  <div class="page-number">{escape(slide_id)} · 第 {escape(page_part)} 页</div>
</main>
</body>
</html>"""


# --- Layout-specific body renderers ---

def _render_cover_body(slide: dict, project_name: str) -> tuple[str, str]:
    """Cover page: large project name, manager, date."""
    facts = slide.get("facts", [])
    items = "\n".join(f'<div class="cover-item">{escape(str(f))}</div>' for f in facts)
    css = f"""
      .cover-body {{
        position: absolute; top: 50%; left: 60px; right: 60px;
        transform: translateY(-30%); text-align: center;
      }}
      .cover-title {{ font-size: 72px; font-weight: 700; color: {COLORS['navy']}; margin-bottom: 24px; }}
      .cover-subtitle {{ font-size: 32px; color: {COLORS['blue']}; margin-bottom: 48px; }}
      .cover-item {{
        font-size: 22px; color: {COLORS['gray_dark']}; margin: 14px 0;
        padding: 8px 24px; display: inline-block;
      }}
    """
    body = f"""
      <div class="cover-body">
        <div class="cover-title">{escape(project_name)}</div>
        <div class="cover-subtitle">财务尽职调查报告</div>
        {items}
      </div>
    """
    return body, css


def _render_toc_body(slide: dict, project_name: str) -> tuple[str, str]:
    """Table of contents: numbered list of sections."""
    facts = slide.get("facts", [])
    items = "\n".join(
        f'<li class="toc-item"><span class="toc-num">{i+1:02d}</span> '
        f'<span class="toc-name">{escape(str(f).split(". ", 1)[-1] if ". " in str(f) else str(f))}</span></li>'
        for i, f in enumerate(facts)
    )
    css = f"""
      .toc-list {{ list-style: none; margin: 0 80px; padding: 40px 0; }}
      .toc-item {{
        display: flex; align-items: center; padding: 18px 0;
        border-bottom: 1px solid {COLORS['gray_border']};
        font-size: 26px; color: {COLORS['navy']};
      }}
      .toc-num {{
        background: {COLORS['blue']}; color: white;
        width: 48px; height: 48px; border-radius: 50%;
        display: inline-flex; align-items: center; justify-content: center;
        font-weight: 700; font-size: 18px; margin-right: 24px;
      }}
      .toc-name {{ flex: 1; }}
    """
    return f'<ul class="toc-list">{items}</ul>', css


def _render_summary_body(slide: dict, project_name: str) -> tuple[str, str]:
    """Executive summary: large metric cards."""
    facts = slide.get("facts", [])
    cards = "\n".join(
        f'<div class="summary-card">{escape(str(f))}</div>' for f in facts
    )
    css = f"""
      .summary-grid {{
        display: grid; grid-template-columns: repeat(2, 1fr); gap: 24px; padding: 20px 0;
      }}
      .summary-card {{
        background: linear-gradient(135deg, #F0F8FE, white);
        border-left: 6px solid {COLORS['blue']};
        padding: 28px 32px; font-size: 22px; color: {COLORS['navy']};
        border-radius: 6px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.04);
        line-height: 1.5;
      }}
    """
    return f'<div class="summary-grid">{cards}</div>', css


def _render_table_body(slide: dict, project_name: str) -> tuple[str, str]:
    """Table layout: header + rows."""
    rows = slide.get("table_rows", [])
    if not rows:
        # Fallback: render facts
        facts = slide.get("facts", [])
        items = "\n".join(f'<li class="fact-item">{escape(str(f))}</li>' for f in facts)
        return f'<ul class="facts-list">{items}</ul>', _facts_css()

    header = rows[0]
    body_rows = rows[1:]
    th_html = "".join(f'<th>{escape(str(h))}</th>' for h in header)
    tr_html = "\n".join(
        '<tr>' + "".join(f'<td>{escape(str(c))}</td>' for c in row) + '</tr>'
        for row in body_rows
    )
    css = f"""
      .data-table {{ width: 100%; border-collapse: collapse; font-size: 16px; color: {COLORS['navy']}; }}
      .data-table thead th {{
        background: {COLORS['navy']}; color: white;
        padding: 14px 16px; text-align: left; font-weight: 600;
        border-right: 1px solid rgba(255,255,255,0.1);
      }}
      .data-table thead th:last-child {{ border-right: none; }}
      .data-table tbody td {{
        padding: 12px 16px; border-bottom: 1px solid {COLORS['gray_border']};
      }}
      .data-table tbody tr:nth-child(even) {{ background: #FAFBFC; }}
      .data-table tbody tr:hover {{ background: #F0F8FE; }}
    """
    return f'<table class="data-table"><thead><tr>{th_html}</tr></thead><tbody>{tr_html}</tbody></table>', css


def _render_finding_grid_body(slide: dict, project_name: str) -> tuple[str, str]:
    """Finding grid: 2x2 cards with risk level color coding."""
    cards = slide.get("cards", [])
    if not cards:
        return '<div style="text-align:center;color:#999;padding-top:120px;font-size:22px;">暂无系统识别风险</div>', ""

    level_colors = {
        "高": (COLORS['red'], COLORS['red_bg']),
        "中": (COLORS['amber'], COLORS['amber_bg']),
        "低": (COLORS['blue'], "#E3F2FD"),
    }
    items = []
    for c in cards:
        if isinstance(c, dict):
            level = c.get("level", "中")
            border, bg = level_colors.get(level, (COLORS['amber'], COLORS['amber_bg']))
            items.append(f"""
              <div class="finding-card" style="border-left-color:{border};background:{bg}">
                <div class="finding-header">
                  <span class="finding-level" style="background:{border}">{escape(str(level))}</span>
                  <span class="finding-title">{escape(str(c.get('title', '')))}</span>
                </div>
                <div class="finding-basis">{escape(str(c.get('basis', '')))}</div>
                <div class="finding-rec">建议：{escape(str(c.get('recommendation', '')))}</div>
              </div>
            """)
        else:
            items.append(f'<div class="finding-card" style="border-left-color:{COLORS["amber"]};background:{COLORS["amber_bg"]}">{escape(str(c))}</div>')

    css = f"""
      .finding-grid-container {{
        display: grid; grid-template-columns: repeat(2, 1fr); gap: 20px; padding: 16px 0;
      }}
      .finding-card {{
        border-left: 6px solid {COLORS['amber']};
        padding: 20px; border-radius: 6px; font-size: 15px;
        color: {COLORS['navy']};
      }}
      .finding-header {{ display: flex; align-items: center; gap: 12px; margin-bottom: 12px; }}
      .finding-level {{
        color: white; padding: 4px 10px; border-radius: 4px;
        font-size: 12px; font-weight: 600;
      }}
      .finding-title {{ font-weight: 600; font-size: 18px; flex: 1; }}
      .finding-basis {{ font-size: 14px; line-height: 1.6; margin-bottom: 10px; }}
      .finding-rec {{ font-size: 13px; color: {COLORS['gray_dark']}; font-style: italic; }}
    """
    return f'<div class="finding-grid-container">{"".join(items)}</div>', css


def _render_content_body(slide: dict, project_name: str) -> tuple[str, str]:
    """Content layout: bullet list with subtle styling."""
    facts = slide.get("facts", [])
    items = "\n".join(f'<li class="fact-item">{escape(str(f))}</li>' for f in facts)
    if not items:
        items = '<li class="fact-item placeholder">内容待补充</li>'
    return f'<ul class="facts-list">{items}</ul>', _facts_css()


def _render_image_text_body(slide: dict, project_name: str) -> tuple[str, str]:
    """Image+text layout: placeholder image on left, bullets on right."""
    facts = slide.get("facts", [])
    items = "\n".join(f'<li class="fact-item">{escape(str(f))}</li>' for f in facts)
    css = f"""
      .image-text-container {{ display: flex; gap: 32px; height: 100%; }}
      .image-placeholder {{
        flex: 1; background: {COLORS['gray_light']};
        border: 2px dashed {COLORS['gray_border']};
        display: flex; align-items: center; justify-content: center;
        color: #999; font-size: 18px;
        min-height: 400px;
      }}
      .text-side {{ flex: 1; }}
      {_facts_css_inline()}
    """
    body = f"""
      <div class="image-text-container">
        <div class="image-placeholder">图示占位 · 待导入</div>
        <div class="text-side"><ul class="facts-list">{items}</ul></div>
      </div>
    """
    return body, css


def _render_appendix_body(slide: dict, project_name: str) -> tuple[str, str]:
    """Appendix: dense small-font table."""
    rows = slide.get("table_rows", [])
    if not rows:
        return _render_content_body(slide, project_name)
    body, css = _render_table_body(slide, project_name)
    # Override with denser styling
    dense_css = """
      .data-table { font-size: 13px; }
      .data-table thead th { padding: 8px 12px; }
      .data-table tbody td { padding: 6px 12px; }
    """
    return body, css + dense_css


def _facts_css() -> str:
    return f"""
      .facts-list {{ list-style: none; margin: 0; padding: 0; }}
      {_facts_css_inline()}
    """


def _facts_css_inline() -> str:
    return f"""
      .fact-item {{
        background: #FAFBFC; border-left: 4px solid {COLORS['blue']};
        padding: 14px 20px; margin-bottom: 10px;
        font-size: 18px; color: {COLORS['navy']}; line-height: 1.55;
        border-radius: 0 4px 4px 0;
      }}
      .fact-item.placeholder {{ color: #999; font-style: italic; border-left-color: {COLORS['gray_border']}; }}
    """


# --- Layout dispatcher ---

LAYOUT_RENDERERS = {
    "cover": _render_cover_body,
    "toc": _render_toc_body,
    "summary": _render_summary_body,
    "table": _render_table_body,
    "finding_grid": _render_finding_grid_body,
    "content": _render_content_body,
    "image_text": _render_image_text_body,
    "appendix": _render_appendix_body,
}


def render_slide_html(slide: dict, project_name: str) -> str:
    """Render a single slide using its declared layout. Falls back to content layout."""
    layout = slide.get("layout", "content")
    renderer = LAYOUT_RENDERERS.get(layout, _render_content_body)
    body, extra_css = renderer(slide, project_name)
    return _render_shell(slide, project_name, body, extra_css)


def render_slides(slides: list[dict], output_dir: Path, project_name: str) -> None:
    """Render a list of slides and write each to {output_dir}/{slide_id}.html."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    for slide in slides:
        slide_id = slide.get("slide_id", "unknown")
        html_content = render_slide_html(slide, project_name)
        (output_dir / f"{slide_id}.html").write_text(html_content, encoding="utf-8")
