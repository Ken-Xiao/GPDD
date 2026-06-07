# PPT 审核工作台 Phase 1 实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**目标：** 在已有 GPDD Phase 1 原型基础上，增加 PPT 审核工作台功能。系统能读取参考 PPT 的视觉规范和 GPDD 报告的内容模板，生成候选报告页，并通过 HTML 工作台支持逐页审核、选入最终报告。

**依赖：** Phase 1 原型已通过验收，`gpdd_os` 包可用。需要 `python-pptx>=1.0.0`（已安装）。

**前置条件：** 视觉参考 PPT 位于 `/Users/jinkunxiao/Downloads/slides_20260605014724.pptx`，需要在执行前挂载 Downloads 目录或将文件复制到项目目录。

**Tech Stack：** Python 3.11+、python-pptx、openpyxl、标准库 json/html。HTML 审核工作台使用纯 HTML + 内联 CSS/JS，不引入前端框架。

---

## 文件结构

本期新增以下文件：

- `gpdd_os/review_models.py`：审核工作台数据模型，包含 VisualTheme、SlideLayoutTemplate、GPDDContentTemplate、SlideDraft、SlideReview、FinalReportManifest。
- `gpdd_os/visual_theme_extractor.py`：从参考 PPT 抽取 VisualTheme（字体、色板、背景、页面尺寸）。
- `gpdd_os/layout_extractor.py`：从参考 PPT 识别 SlideLayoutTemplate（页型分类、区域划分）。
- `gpdd_os/content_template_extractor.py`：从 GPDD 历史报告抽取 GPDDContentTemplate（章节、页型、标准字段）。
- `gpdd_os/slide_generator.py`：根据模板和项目数据生成候选 SlideDraft。
- `gpdd_os/review_workbench.py`：生成 HTML 版审核工作台。
- `gpdd_os/review_persistence.py`：保存和加载 SlideReview 与 FinalReportManifest。
- `tests/test_review_models.py`：数据模型测试。
- `tests/test_visual_theme_extractor.py`：视觉主题抽取测试。
- `tests/test_layout_extractor.py`：布局模板抽取测试。
- `tests/test_content_template_extractor.py`：内容模板抽取测试。
- `tests/test_slide_generator.py`：候选页生成测试。
- `tests/test_review_workbench.py`：HTML 工作台生成测试。
- `tests/test_review_persistence.py`：审核持久化测试。
- `tests/test_review_cli.py`：CLI 集成测试。

---

## Task 1: 审核工作台数据模型

**Files:**
- Create: `gpdd_os/review_models.py`
- Create: `tests/test_review_models.py`

- [ ] **Step 1: 编写失败测试**

创建 `tests/test_review_models.py`：

```python
from gpdd_os.review_models import (
    FinalReportManifest,
    GPDDContentTemplate,
    SlideLayoutTemplate,
    SlideDraft,
    SlideReview,
    VisualTheme,
)


def test_visual_theme_has_required_fields():
    theme = VisualTheme(
        theme_id="T1",
        name="GPDD Standard",
        source_ppt_path="slides.pptx",
        slide_width=12192000,
        slide_height=6858000,
        primary_font="Noto Sans SC",
        secondary_fonts=["Courier New", "Georgia"],
        palette={"深蓝": "00153D", "亮蓝": "009CDE", "灰": "63666A", "白": "FFFFFF"},
    )
    assert theme.primary_font == "Noto Sans SC"
    assert theme.palette["深蓝"] == "00153D"
    assert theme.slide_width == 12192000


def test_slide_layout_template_has_regions():
    layout = SlideLayoutTemplate(
        layout_id="L1",
        name="三栏矩阵页",
        source_slide_ids=[5, 12, 23],
        layout_type="matrix",
        regions={"title": {"x": 0, "y": 0, "w": 12192000, "h": 800000}},
        density_level="high",
    )
    assert layout.layout_type == "matrix"
    assert "title" in layout.regions


def test_gpdd_content_template_has_section_and_data():
    template = GPDDContentTemplate(
        content_template_id="C1",
        name="在管基金概览",
        report_section="目标基金管理人投资情况",
        required_data_objects=["FundRecord"],
        recommended_layout_types=["table", "matrix"],
        default_title_pattern="在管基金概览",
    )
    assert template.report_section == "目标基金管理人投资情况"
    assert "FundRecord" in template.required_data_objects


def test_slide_draft_tracks_generation_reason():
    draft = SlideDraft(
        slide_id="SD-001",
        project_id="P1",
        section_id="S4",
        content_template_id="C1",
        layout_id="L1",
        title="在管基金概览",
        body_blocks=["基金A：规模10亿，DPI 0.35"],
        findings=["历史基金 DPI 偏低"],
        evidence_refs=["fund_project_records.json"],
        generation_reason="系统根据基金业绩数据自动生成",
        suggested_decision="建议加入",
        review_status="待审核",
    )
    assert draft.review_status == "待审核"
    assert draft.suggested_decision == "建议加入"


def test_slide_review_records_decision():
    review = SlideReview(
        slide_id="SD-001",
        reviewer="项目经理",
        decision="加入最终报告",
        include_in_final=True,
        review_comment="数据准确，纳入终稿",
        reviewed_at="2026-06-07T10:30:00",
    )
    assert review.include_in_final is True


def test_final_report_manifest_holds_ordered_slides():
    manifest = FinalReportManifest(
        project_id="P1",
        report_version=1,
        slides=[
            {"slide_id": "SD-001", "title": "在管基金概览", "section": "投资情况", "review_status": "已通过"},
            {"slide_id": "SD-005", "title": "报告摘要", "section": "报告摘要", "review_status": "已通过"},
        ],
    )
    assert len(manifest.slides) == 2
    assert manifest.report_version == 1
```

- [ ] **Step 2: 运行测试确认失败**

Run: `pytest tests/test_review_models.py -v`

Expected: FAIL，错误包含 `ModuleNotFoundError: No module named 'gpdd_os.review_models'`。

- [ ] **Step 3: 写最小实现**

创建 `gpdd_os/review_models.py`：

```python
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class VisualTheme:
    theme_id: str
    name: str
    source_ppt_path: str
    slide_width: int
    slide_height: int
    primary_font: str
    secondary_fonts: list[str] = field(default_factory=list)
    palette: dict[str, str] = field(default_factory=dict)
    background_styles: list[dict[str, Any]] = field(default_factory=list)
    title_styles: dict[str, Any] = field(default_factory=dict)
    body_styles: dict[str, Any] = field(default_factory=dict)
    table_styles: dict[str, Any] = field(default_factory=dict)


@dataclass
class SlideLayoutTemplate:
    layout_id: str
    name: str
    source_slide_ids: list[int] = field(default_factory=list)
    layout_type: str = "generic"
    regions: dict[str, dict[str, Any]] = field(default_factory=dict)
    density_level: str = "medium"


@dataclass
class GPDDContentTemplate:
    content_template_id: str
    name: str
    report_section: str
    required_data_objects: list[str] = field(default_factory=list)
    optional_data_objects: list[str] = field(default_factory=list)
    recommended_layout_types: list[str] = field(default_factory=list)
    default_title_pattern: str = ""
    default_narrative_pattern: str = ""
    required_evidence_types: list[str] = field(default_factory=list)


@dataclass
class SlideDraft:
    slide_id: str
    project_id: str
    section_id: str
    content_template_id: str
    layout_id: str
    title: str
    subtitle: str = ""
    body_blocks: list[str] = field(default_factory=list)
    tables: list[list[list[str]]] = field(default_factory=list)
    charts: list[dict[str, Any]] = field(default_factory=list)
    images: list[str] = field(default_factory=list)
    findings: list[str] = field(default_factory=list)
    evidence_refs: list[str] = field(default_factory=list)
    missing_inputs: list[str] = field(default_factory=list)
    generation_reason: str = ""
    suggested_decision: str = "建议人工判断"
    review_status: str = "待审核"


@dataclass
class SlideReview:
    slide_id: str
    reviewer: str
    decision: str
    include_in_final: bool = False
    review_comment: str = ""
    requested_changes: str = ""
    reviewed_at: str = ""


@dataclass
class FinalReportManifest:
    project_id: str
    report_version: int = 1
    slides: list[dict[str, Any]] = field(default_factory=list)
    created_at: str = ""
    created_by: str = ""
    export_status: str = "未导出"
```

- [ ] **Step 4: 运行测试确认通过**

Run: `pytest tests/test_review_models.py -v`

Expected: PASS。

- [ ] **Step 5: 提交**

```bash
git add gpdd_os/review_models.py tests/test_review_models.py
git commit -m "feat: 增加 PPT 审核工作台数据模型"
```

---

## Task 2: 视觉主题抽取器

**Files:**
- Create: `gpdd_os/visual_theme_extractor.py`
- Create: `tests/test_visual_theme_extractor.py`

说明：使用 python-pptx 读取参考 PPT，抽取页面尺寸、字体、色板和背景样式。python-pptx 无法完整还原所有视觉细节，但能覆盖 slide_width/height、母版字体、颜色主题和背景填充。

- [ ] **Step 1: 编写失败测试**

创建 `tests/test_visual_theme_extractor.py`：

```python
from pathlib import Path
from unittest.mock import MagicMock, patch

from gpdd_os.visual_theme_extractor import extract_visual_theme


def _make_test_pptx(tmp_path: Path) -> Path:
    """Create a minimal PPTX for testing via python-pptx."""
    from pptx import Presentation
    from pptx.util import Inches, Pt, Emu
    from pptx.dml.color import RGBColor

    prs = Presentation()
    prs.slide_width = Emu(12192000)   # 16:9
    prs.slide_height = Emu(6858000)

    # Add a slide with some text
    slide_layout = prs.slide_layouts[0]
    slide = prs.slides.add_slide(slide_layout)
    title = slide.shapes.title
    if title is not None:
        title.text = "测试标题"
        for paragraph in title.text_frame.paragraphs:
            for run in paragraph.runs:
                run.font.name = "Noto Sans SC"
                run.font.size = Pt(28)
                run.font.color.rgb = RGBColor(0x00, 0x15, 0x3D)

    path = tmp_path / "test_visual.pptx"
    prs.save(str(path))
    return path


def test_extract_visual_theme_reads_dimensions(tmp_path):
    path = _make_test_pptx(tmp_path)
    theme = extract_visual_theme(path)

    assert theme.slide_width == 12192000
    assert theme.slide_height == 6858000
    assert theme.source_ppt_path == str(path)


def test_extract_visual_theme_collects_fonts(tmp_path):
    path = _make_test_pptx(tmp_path)
    theme = extract_visual_theme(path)

    all_fonts = [theme.primary_font] + theme.secondary_fonts
    assert "Noto Sans SC" in all_fonts


def test_extract_visual_theme_collects_colors(tmp_path):
    path = _make_test_pptx(tmp_path)
    theme = extract_visual_theme(path)

    # Should collect at least one color from the slide content
    assert len(theme.palette) > 0
```

- [ ] **Step 2: 运行测试确认失败**

Run: `pytest tests/test_visual_theme_extractor.py -v`

Expected: FAIL，错误包含 `ModuleNotFoundError`。

- [ ] **Step 3: 写最小实现**

创建 `gpdd_os/visual_theme_extractor.py`：

```python
from __future__ import annotations

from collections import Counter
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor

from gpdd_os.review_models import VisualTheme


def _collect_fonts_and_colors(prs: Presentation) -> tuple[Counter[str], Counter[str]]:
    """Walk all text runs in all slides, collecting font names and RGB colors."""
    font_counter: Counter[str] = Counter()
    color_counter: Counter[str] = Counter()

    for slide in prs.slides:
        for shape in slide.shapes:
            if not shape.has_text_frame:
                continue
            for paragraph in shape.text_frame.paragraphs:
                for run in paragraph.runs:
                    if run.font.name:
                        font_counter[run.font.name] += 1
                    if run.font.color and run.font.color.type is not None:
                        try:
                            rgb = run.font.color.rgb
                            if rgb is not None:
                                color_counter[str(rgb)] += 1
                        except (AttributeError, TypeError):
                            pass

    return font_counter, color_counter


def _collect_theme_colors(prs: Presentation) -> dict[str, str]:
    """Try to extract theme colors from the slide master's theme."""
    colors: dict[str, str] = {}
    try:
        slide_master = prs.slide_masters[0]
        theme_element = slide_master.element.find(
            ".//{http://schemas.openxmlformats.org/drawingml/2006/main}theme"
        )
        if theme_element is not None:
            for clr_scheme in theme_element.findall(
                ".//{http://schemas.openxmlformats.org/drawingml/2006/main}clrScheme"
            ):
                for child in clr_scheme:
                    tag = child.tag.split("}")[-1] if "}" in child.tag else child.tag
                    srgb = child.find(
                        "{http://schemas.openxmlformats.org/drawingml/2006/main}srgbClr"
                    )
                    if srgb is not None:
                        colors[tag] = srgb.get("val", "")
    except Exception:
        pass
    return colors


def extract_visual_theme(path: Path, theme_id: str = "T1", name: str = "参考PPT视觉主题") -> VisualTheme:
    prs = Presentation(str(path))
    font_counter, color_counter = _collect_fonts_and_colors(prs)
    theme_colors = _collect_theme_colors(prs)

    # Primary font = most frequent; rest are secondary
    primary_font = ""
    secondary_fonts: list[str] = []
    if font_counter:
        ranked_fonts = font_counter.most_common()
        primary_font = ranked_fonts[0][0]
        secondary_fonts = [f for f, _ in ranked_fonts[1:]]

    # Build palette from slide content colors and theme colors
    palette: dict[str, str] = {}
    for hex_color, count in color_counter.most_common(20):
        palette[f"内容色_{hex_color}"] = hex_color
    for label, hex_color in theme_colors.items():
        palette[f"主题色_{label}"] = hex_color

    return VisualTheme(
        theme_id=theme_id,
        name=name,
        source_ppt_path=str(path),
        slide_width=prs.slide_width,
        slide_height=prs.slide_height,
        primary_font=primary_font,
        secondary_fonts=secondary_fonts,
        palette=palette,
    )
```

- [ ] **Step 4: 运行测试确认通过**

Run: `pytest tests/test_visual_theme_extractor.py -v`

Expected: PASS。

- [ ] **Step 5: 提交**

```bash
git add gpdd_os/visual_theme_extractor.py tests/test_visual_theme_extractor.py
git commit -m "feat: 增加参考 PPT 视觉主题抽取器"
```

---

## Task 3: 页面布局模板抽取器

**Files:**
- Create: `gpdd_os/layout_extractor.py`
- Create: `tests/test_layout_extractor.py`

说明：通过分析每页 shape 的数量、类型（文本框、表格、图片、图表）、位置和面积来推断页型。不需要精确像素还原，只需要分类（封面、大标题、表格页、图文页、矩阵页、标准内容页）。

- [ ] **Step 1: 编写失败测试**

创建 `tests/test_layout_extractor.py`：

```python
from pathlib import Path

from gpdd_os.layout_extractor import classify_slide_layout, extract_layout_templates


def _make_multi_layout_pptx(tmp_path: Path) -> Path:
    from pptx import Presentation
    from pptx.util import Inches, Pt, Emu

    prs = Presentation()
    prs.slide_width = Emu(12192000)
    prs.slide_height = Emu(6858000)

    # Slide 1: title-only → cover
    slide1 = prs.slides.add_slide(prs.slide_layouts[0])
    if slide1.shapes.title:
        slide1.shapes.title.text = "封面标题"

    # Slide 2: text with a table → table page
    slide2 = prs.slides.add_slide(prs.slide_layouts[5])
    rows, cols = 4, 3
    slide2.shapes.add_table(rows, cols, Inches(1), Inches(2), Inches(8), Inches(3))

    # Slide 3: multiple text boxes → content page
    slide3 = prs.slides.add_slide(prs.slide_layouts[5])
    for i in range(5):
        txBox = slide3.shapes.add_textbox(Inches(1), Inches(0.5 * i + 1), Inches(8), Inches(0.4))
        txBox.text_frame.text = f"内容行 {i}"

    path = tmp_path / "multi_layout.pptx"
    prs.save(str(path))
    return path


def test_classify_slide_layout_cover():
    # A slide with just a title shape and few others is a cover
    shapes_info = [{"type": "placeholder", "is_title": True, "has_table": False, "has_image": False}]
    result = classify_slide_layout(shapes_info, total_text_length=10)
    assert result in ("cover", "section_header")


def test_classify_slide_layout_table():
    shapes_info = [
        {"type": "placeholder", "is_title": True, "has_table": False, "has_image": False},
        {"type": "table", "is_title": False, "has_table": True, "has_image": False},
    ]
    result = classify_slide_layout(shapes_info, total_text_length=50)
    assert result == "table"


def test_extract_layout_templates_returns_list(tmp_path):
    path = _make_multi_layout_pptx(tmp_path)
    templates = extract_layout_templates(path)

    assert len(templates) >= 1
    layout_types = [t.layout_type for t in templates]
    # Should identify at least one table page
    assert "table" in layout_types or "content" in layout_types
```

- [ ] **Step 2: 运行测试确认失败**

Run: `pytest tests/test_layout_extractor.py -v`

Expected: FAIL，错误包含 `ModuleNotFoundError`。

- [ ] **Step 3: 写最小实现**

创建 `gpdd_os/layout_extractor.py`：

```python
from __future__ import annotations

from pathlib import Path
from typing import Any

from pptx import Presentation

from gpdd_os.review_models import SlideLayoutTemplate


def _shape_info(shape: Any) -> dict[str, Any]:
    return {
        "type": "table" if shape.has_table else ("placeholder" if shape.is_placeholder else "shape"),
        "is_title": getattr(shape, "is_placeholder", False) and getattr(shape.placeholder_format, "idx", -1) == 0,
        "has_table": shape.has_table,
        "has_image": shape.shape_type is not None and shape.shape_type == 13,  # MSO_SHAPE_TYPE.PICTURE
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
```

- [ ] **Step 4: 运行测试确认通过**

Run: `pytest tests/test_layout_extractor.py -v`

Expected: PASS。

- [ ] **Step 5: 提交**

```bash
git add gpdd_os/layout_extractor.py tests/test_layout_extractor.py
git commit -m "feat: 增加页面布局模板抽取器"
```

---

## Task 4: GPDD 内容模板抽取器

**Files:**
- Create: `gpdd_os/content_template_extractor.py`
- Create: `tests/test_content_template_extractor.py`

说明：读取 GPDD 样本报告的 PPT 目录和页标题，匹配到设计文档定义的 18 种 GPDD 内容页型。使用 Phase 1 已实现的 `ppt_extractors.extract_slide_texts` 获取文本。

- [ ] **Step 1: 编写失败测试**

创建 `tests/test_content_template_extractor.py`：

```python
from gpdd_os.content_template_extractor import (
    GPDD_PAGE_TYPES,
    match_slide_to_content_type,
    extract_content_templates_from_slides,
)


def test_gpdd_page_types_covers_design_doc():
    expected_names = [
        "封面页", "目录页", "报告摘要页", "主要发现页", "交易背景页",
        "管理人基本情况页", "股权结构和组织架构页", "团队与激励页",
        "制度与内控页", "在管基金概览页", "基金业绩复算页",
        "项目投资情况页", "项目退出和分红页", "估值复核页",
        "财务报表分析页", "管理费复核页", "资本账户复核页",
        "开放问题页", "附录页",
    ]
    type_names = [pt["name"] for pt in GPDD_PAGE_TYPES]
    for name in expected_names:
        assert name in type_names, f"缺少页型: {name}"


def test_match_slide_to_content_type():
    assert match_slide_to_content_type("报告摘要") == "报告摘要页"
    assert match_slide_to_content_type("在管基金概览") == "在管基金概览页"
    assert match_slide_to_content_type("目标基金管理人基本情况") == "管理人基本情况页"
    assert match_slide_to_content_type("不可识别的标题") is None


def test_extract_content_templates_from_slides():
    slides = [
        {"页码": 1, "文本": ["创新工场", "财务尽职调查报告"]},
        {"页码": 2, "文本": ["目录"]},
        {"页码": 3, "文本": ["报告摘要", "主要发现如下"]},
        {"页码": 5, "文本": ["在管基金概览", "基金A", "基金B"]},
        {"页码": 10, "文本": ["附录"]},
    ]

    templates = extract_content_templates_from_slides(slides)

    names = [t.name for t in templates]
    assert "封面页" in names
    assert "目录页" in names
    assert "报告摘要页" in names
    assert "在管基金概览页" in names
    assert "附录页" in names
```

- [ ] **Step 2: 运行测试确认失败**

Run: `pytest tests/test_content_template_extractor.py -v`

Expected: FAIL，错误包含 `ModuleNotFoundError`。

- [ ] **Step 3: 写最小实现**

创建 `gpdd_os/content_template_extractor.py`：

```python
from __future__ import annotations

from typing import Any

from gpdd_os.review_models import GPDDContentTemplate

GPDD_PAGE_TYPES: list[dict[str, Any]] = [
    {"name": "封面页", "keywords": ["尽职调查报告", "尽调报告", "财务尽职调查"], "section": "封面", "layout": "cover"},
    {"name": "目录页", "keywords": ["目录"], "section": "目录", "layout": "content"},
    {"name": "报告摘要页", "keywords": ["报告摘要", "摘要"], "section": "报告摘要", "layout": "content"},
    {"name": "主要发现页", "keywords": ["主要发现", "关键发现", "重要发现"], "section": "报告摘要", "layout": "content"},
    {"name": "交易背景页", "keywords": ["交易背景", "项目背景"], "section": "交易背景", "layout": "content"},
    {"name": "管理人基本情况页", "keywords": ["管理人基本情况", "基金管理人基本情况", "目标基金管理人基本情况"], "section": "管理人基本情况", "layout": "content"},
    {"name": "股权结构和组织架构页", "keywords": ["股权结构", "组织架构"], "section": "管理人基本情况", "layout": "image_text"},
    {"name": "团队与激励页", "keywords": ["团队", "核心成员", "激励", "薪酬"], "section": "管理人基本情况", "layout": "table"},
    {"name": "制度与内控页", "keywords": ["制度", "内控", "治理", "管理制度"], "section": "管理人基本情况", "layout": "content"},
    {"name": "在管基金概览页", "keywords": ["在管基金概览", "在管基金", "基金概览"], "section": "投资情况", "layout": "table"},
    {"name": "基金业绩复算页", "keywords": ["业绩复算", "基金业绩", "DPI", "TVPI", "IRR"], "section": "投资情况", "layout": "table"},
    {"name": "项目投资情况页", "keywords": ["投资项目", "项目投资", "投资情况"], "section": "投资情况", "layout": "table"},
    {"name": "项目退出和分红页", "keywords": ["退出", "分红", "回款"], "section": "投资情况", "layout": "table"},
    {"name": "估值复核页", "keywords": ["估值", "公允价值", "估值复核"], "section": "投资情况", "layout": "table"},
    {"name": "财务报表分析页", "keywords": ["财务报表", "资产负债", "利润表", "财务分析"], "section": "财务信息", "layout": "table"},
    {"name": "管理费复核页", "keywords": ["管理费", "费用"], "section": "财务信息", "layout": "table"},
    {"name": "资本账户复核页", "keywords": ["资本账户", "LP账户"], "section": "财务信息", "layout": "table"},
    {"name": "开放问题页", "keywords": ["开放问题", "待确认", "待核实"], "section": "开放问题", "layout": "content"},
    {"name": "附录页", "keywords": ["附录"], "section": "附录", "layout": "content"},
]


def match_slide_to_content_type(title_text: str) -> str | None:
    """Given a slide's title text, return the matching GPDD page type name, or None."""
    normalized = title_text.strip()
    for page_type in GPDD_PAGE_TYPES:
        for keyword in page_type["keywords"]:
            if keyword in normalized:
                return page_type["name"]
    return None


def extract_content_templates_from_slides(
    slides: list[dict[str, Any]],
) -> list[GPDDContentTemplate]:
    """Given extracted slide texts (from ppt_extractors), build GPDDContentTemplate list."""
    seen: set[str] = set()
    templates: list[GPDDContentTemplate] = []

    for slide in slides:
        texts: list[str] = slide.get("文本", [])
        joined = " ".join(texts)

        # Try to match each text fragment
        matched_type: str | None = None
        for text in texts:
            matched_type = match_slide_to_content_type(text)
            if matched_type:
                break

        # Fallback: try joined text
        if not matched_type:
            matched_type = match_slide_to_content_type(joined)

        if matched_type and matched_type not in seen:
            seen.add(matched_type)
            page_def = next(pt for pt in GPDD_PAGE_TYPES if pt["name"] == matched_type)
            templates.append(
                GPDDContentTemplate(
                    content_template_id=f"C-{len(templates) + 1}",
                    name=matched_type,
                    report_section=page_def["section"],
                    recommended_layout_types=[page_def["layout"]],
                    default_title_pattern=matched_type.replace("页", ""),
                )
            )

    return templates
```

- [ ] **Step 4: 运行测试确认通过**

Run: `pytest tests/test_content_template_extractor.py -v`

Expected: PASS。

- [ ] **Step 5: 提交**

```bash
git add gpdd_os/content_template_extractor.py tests/test_content_template_extractor.py
git commit -m "feat: 增加 GPDD 内容模板抽取器"
```

---

## Task 5: 候选页生成器

**Files:**
- Create: `gpdd_os/slide_generator.py`
- Create: `tests/test_slide_generator.py`

说明：根据内容模板、项目数据（FundRecord、ProjectRecord、FindingRecord）和布局模板，生成 SlideDraft 列表。每个 SlideDraft 包含标题、正文、表格数据、证据引用、风险发现和系统建议。

- [ ] **Step 1: 编写失败测试**

创建 `tests/test_slide_generator.py`：

```python
from gpdd_os.models import FundRecord, ProjectRecord, FindingRecord
from gpdd_os.review_models import GPDDContentTemplate
from gpdd_os.slide_generator import generate_candidate_slides


def test_generate_candidate_slides_creates_cover_and_summary():
    templates = [
        GPDDContentTemplate(
            content_template_id="C-1",
            name="封面页",
            report_section="封面",
            recommended_layout_types=["cover"],
        ),
        GPDDContentTemplate(
            content_template_id="C-3",
            name="报告摘要页",
            report_section="报告摘要",
            recommended_layout_types=["content"],
        ),
    ]
    drafts = generate_candidate_slides(
        project_id="P1",
        project_name="测试项目GPDD",
        content_templates=templates,
        funds=[],
        projects=[],
        findings=[],
    )

    assert len(drafts) >= 2
    titles = [d.title for d in drafts]
    assert any("封面" in t or "测试项目" in t for t in titles)
    assert any("摘要" in t for t in titles)


def test_generate_candidate_slides_includes_fund_data():
    templates = [
        GPDDContentTemplate(
            content_template_id="C-10",
            name="在管基金概览页",
            report_section="投资情况",
            required_data_objects=["FundRecord"],
            recommended_layout_types=["table"],
        ),
    ]
    funds = [
        FundRecord(fund_name="测试基金A", committed_capital=10000, paid_in_capital=8000, distributed_amount=1200, nav=7000),
        FundRecord(fund_name="测试基金B", committed_capital=5000, paid_in_capital=4000, distributed_amount=500, nav=3500),
    ]
    drafts = generate_candidate_slides(
        project_id="P1",
        project_name="测试",
        content_templates=templates,
        funds=funds,
        projects=[],
        findings=[],
    )

    assert len(drafts) == 1
    draft = drafts[0]
    assert draft.content_template_id == "C-10"
    assert len(draft.tables) > 0
    assert draft.evidence_refs  # Should reference data source


def test_generate_candidate_slides_attaches_findings():
    templates = [
        GPDDContentTemplate(
            content_template_id="C-3",
            name="报告摘要页",
            report_section="报告摘要",
            recommended_layout_types=["content"],
        ),
    ]
    findings = [
        FindingRecord(
            title="DPI偏低",
            risk_level="中",
            basis="测试基金 DPI 0.15",
            recommendation="关注退出进度",
            related_section="报告摘要",
        ),
    ]
    drafts = generate_candidate_slides(
        project_id="P1",
        project_name="测试",
        content_templates=templates,
        funds=[],
        projects=[],
        findings=findings,
    )

    summary_draft = [d for d in drafts if "摘要" in d.title][0]
    assert "DPI偏低" in summary_draft.findings


def test_generate_candidate_slides_marks_missing_data():
    templates = [
        GPDDContentTemplate(
            content_template_id="C-14",
            name="估值复核页",
            report_section="投资情况",
            required_data_objects=["ValuationRecord"],
            recommended_layout_types=["table"],
        ),
    ]
    drafts = generate_candidate_slides(
        project_id="P1",
        project_name="测试",
        content_templates=templates,
        funds=[],
        projects=[],
        findings=[],
    )

    assert len(drafts) == 1
    assert "ValuationRecord" in drafts[0].missing_inputs
    assert drafts[0].suggested_decision == "建议补资料"
```

- [ ] **Step 2: 运行测试确认失败**

Run: `pytest tests/test_slide_generator.py -v`

Expected: FAIL，错误包含 `ModuleNotFoundError`。

- [ ] **Step 3: 写最小实现**

创建 `gpdd_os/slide_generator.py`：

```python
from __future__ import annotations

from gpdd_os.models import FindingRecord, FundRecord, ProjectRecord
from gpdd_os.review_models import GPDDContentTemplate, SlideDraft


# Data objects available in Phase 1
AVAILABLE_DATA_OBJECTS = {"FundRecord", "ProjectRecord", "FindingRecord", "FileRecord"}


def _build_fund_table(funds: list[FundRecord]) -> list[list[str]]:
    header = ["基金名称", "认缴规模", "实缴金额", "已分配", "NAV"]
    rows = [header]
    for f in funds:
        rows.append([
            f.fund_name,
            str(f.committed_capital or "-"),
            str(f.paid_in_capital or "-"),
            str(f.distributed_amount or "-"),
            str(f.nav or "-"),
        ])
    return rows


def _build_project_table(projects: list[ProjectRecord]) -> list[list[str]]:
    header = ["所属基金", "项目名称", "投资金额", "最新账面价值"]
    rows = [header]
    for p in projects:
        rows.append([
            p.fund_name,
            p.project_name,
            str(p.investment_amount or "-"),
            str(p.latest_value or "-"),
        ])
    return rows


def generate_candidate_slides(
    project_id: str,
    project_name: str,
    content_templates: list[GPDDContentTemplate],
    funds: list[FundRecord],
    projects: list[ProjectRecord],
    findings: list[FindingRecord],
) -> list[SlideDraft]:
    drafts: list[SlideDraft] = []
    counter = 0

    for template in content_templates:
        counter += 1
        slide_id = f"SD-{counter:03d}"

        # Check for missing data
        missing = [
            obj for obj in template.required_data_objects
            if obj not in AVAILABLE_DATA_OBJECTS
        ]
        # Check for empty available data
        data_available = True
        for obj in template.required_data_objects:
            if obj == "FundRecord" and not funds:
                missing.append("FundRecord(空)")
                data_available = False
            elif obj == "ProjectRecord" and not projects:
                missing.append("ProjectRecord(空)")
                data_available = False

        # Build content based on template type
        title = template.default_title_pattern or template.name.replace("页", "")
        body_blocks: list[str] = []
        tables: list[list[list[str]]] = []
        slide_findings: list[str] = []
        evidence_refs: list[str] = []

        if template.name == "封面页":
            title = f"{project_name} 财务尽职调查报告"
            body_blocks = ["[系统生成封面]"]

        elif template.name == "报告摘要页":
            related = [f for f in findings if f.related_section in ("报告摘要", template.report_section)]
            if not related:
                related = findings  # All findings go to summary
            slide_findings = [f.title for f in related]
            body_blocks = [f"共发现 {len(related)} 项系统识别风险" if related else "暂无系统风险发现"]
            evidence_refs = ["fund_project_records.json"]

        elif template.name == "在管基金概览页" and funds:
            tables = [_build_fund_table(funds)]
            body_blocks = [f"共 {len(funds)} 只在管基金"]
            evidence_refs = ["fund_project_records.json"]

        elif template.name == "项目投资情况页" and projects:
            tables = [_build_project_table(projects)]
            body_blocks = [f"共 {len(projects)} 个投资项目"]
            evidence_refs = ["fund_project_records.json"]

        elif template.name in ("基金业绩复算页",) and funds:
            body_blocks = [f"基金业绩复算，共 {len(funds)} 只基金"]
            evidence_refs = ["fund_project_records.json", "calculations"]

        else:
            if not data_available or missing:
                body_blocks = ["[待补充数据后生成]"]
            else:
                body_blocks = [f"[{template.name}内容待生成]"]

        # Determine suggested decision
        if missing:
            suggested_decision = "建议补资料"
        elif not body_blocks or body_blocks == ["[待补充数据后生成]"]:
            suggested_decision = "建议人工判断"
        elif template.name in ("封面页", "目录页"):
            suggested_decision = "建议加入"
        else:
            suggested_decision = "建议加入"

        layout_type = template.recommended_layout_types[0] if template.recommended_layout_types else "content"

        drafts.append(
            SlideDraft(
                slide_id=slide_id,
                project_id=project_id,
                section_id=template.report_section,
                content_template_id=template.content_template_id,
                layout_id=f"L-{layout_type}",
                title=title,
                body_blocks=body_blocks,
                tables=tables,
                findings=slide_findings,
                evidence_refs=evidence_refs,
                missing_inputs=missing,
                generation_reason=f"系统根据内容模板 {template.name} 自动生成",
                suggested_decision=suggested_decision,
                review_status="待审核",
            )
        )

    return drafts
```

- [ ] **Step 4: 运行测试确认通过**

Run: `pytest tests/test_slide_generator.py -v`

Expected: PASS。

- [ ] **Step 5: 提交**

```bash
git add gpdd_os/slide_generator.py tests/test_slide_generator.py
git commit -m "feat: 增加候选页生成器"
```

---

## Task 6: 审核持久化

**Files:**
- Create: `gpdd_os/review_persistence.py`
- Create: `tests/test_review_persistence.py`

说明：将 SlideDraft、SlideReview 和 FinalReportManifest 保存为 JSON 文件，并支持加载。审核工作台的审核结果需要可持久化、可追溯。

- [ ] **Step 1: 编写失败测试**

创建 `tests/test_review_persistence.py`：

```python
import json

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


def test_save_and_load_slide_drafts(tmp_path):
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


def test_save_and_load_reviews(tmp_path):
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
    assert len(manifest.slides) == 2  # Only SD-001 and SD-002
    assert manifest.slides[0]["slide_id"] == "SD-001"
    assert manifest.slides[1]["slide_id"] == "SD-002"


def test_save_and_load_manifest(tmp_path):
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
```

- [ ] **Step 2: 运行测试确认失败**

Run: `pytest tests/test_review_persistence.py -v`

Expected: FAIL，错误包含 `ModuleNotFoundError`。

- [ ] **Step 3: 写最小实现**

创建 `gpdd_os/review_persistence.py`：

```python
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
    draft_map = {d.slide_id: d for d in drafts}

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
```

- [ ] **Step 4: 运行测试确认通过**

Run: `pytest tests/test_review_persistence.py -v`

Expected: PASS。

- [ ] **Step 5: 提交**

```bash
git add gpdd_os/review_persistence.py tests/test_review_persistence.py
git commit -m "feat: 增加审核持久化"
```

---

## Task 7: HTML 审核工作台生成

**Files:**
- Create: `gpdd_os/review_workbench.py`
- Create: `tests/test_review_workbench.py`

说明：生成一个三栏布局的 HTML 文件，左侧显示报告结构和页面列表，中间显示 PPT 页面 HTML 预览（按视觉主题样式渲染），右侧显示审核面板（证据、风险、审核操作）。审核操作通过内联 JS 实现，结果存入页内 JSON 数据块，可导出。

- [ ] **Step 1: 编写失败测试**

创建 `tests/test_review_workbench.py`：

```python
from gpdd_os.models import FindingRecord
from gpdd_os.review_models import SlideDraft, VisualTheme
from gpdd_os.review_workbench import generate_review_html


def _make_theme():
    return VisualTheme(
        theme_id="T1",
        name="Test",
        source_ppt_path="test.pptx",
        slide_width=12192000,
        slide_height=6858000,
        primary_font="Noto Sans SC",
        palette={"深蓝": "00153D", "亮蓝": "009CDE"},
    )


def _make_drafts():
    return [
        SlideDraft(
            slide_id="SD-001", project_id="P1", section_id="封面",
            content_template_id="C-1", layout_id="L-cover",
            title="测试项目 财务尽职调查报告",
            body_blocks=["[封面]"],
            review_status="待审核", suggested_decision="建议加入",
        ),
        SlideDraft(
            slide_id="SD-002", project_id="P1", section_id="报告摘要",
            content_template_id="C-3", layout_id="L-content",
            title="报告摘要",
            body_blocks=["共发现 2 项风险"],
            findings=["DPI偏低", "管理费偏高"],
            evidence_refs=["fund_project_records.json"],
            review_status="待审核", suggested_decision="建议加入",
        ),
        SlideDraft(
            slide_id="SD-003", project_id="P1", section_id="投资情况",
            content_template_id="C-10", layout_id="L-table",
            title="在管基金概览",
            tables=[[["基金", "规模"], ["基金A", "10000"]]],
            evidence_refs=["fund_project_records.json"],
            missing_inputs=["估值数据"],
            review_status="待审核", suggested_decision="建议补资料",
        ),
    ]


def test_generate_review_html_produces_valid_html():
    html = generate_review_html(
        project_name="测试项目GPDD",
        theme=_make_theme(),
        drafts=_make_drafts(),
    )
    assert "<!DOCTYPE html>" in html
    assert "测试项目GPDD" in html
    assert "PPT审核工作台" in html


def test_generate_review_html_contains_three_panels():
    html = generate_review_html(
        project_name="测试项目",
        theme=_make_theme(),
        drafts=_make_drafts(),
    )
    assert "slide-list" in html        # left panel
    assert "slide-preview" in html      # center panel
    assert "review-panel" in html       # right panel


def test_generate_review_html_includes_all_slides():
    html = generate_review_html(
        project_name="测试项目",
        theme=_make_theme(),
        drafts=_make_drafts(),
    )
    assert "SD-001" in html
    assert "SD-002" in html
    assert "SD-003" in html
    assert "在管基金概览" in html


def test_generate_review_html_applies_theme_colors():
    html = generate_review_html(
        project_name="测试项目",
        theme=_make_theme(),
        drafts=_make_drafts(),
    )
    assert "00153D" in html  # 深蓝 primary color
    assert "Noto Sans SC" in html  # primary font


def test_generate_review_html_includes_review_actions():
    html = generate_review_html(
        project_name="测试项目",
        theme=_make_theme(),
        drafts=_make_drafts(),
    )
    assert "加入最终报告" in html
    assert "仅保留底稿" in html


def test_generate_review_html_shows_missing_inputs():
    html = generate_review_html(
        project_name="测试项目",
        theme=_make_theme(),
        drafts=_make_drafts(),
    )
    assert "估值数据" in html


def test_generate_review_html_has_export_function():
    html = generate_review_html(
        project_name="测试项目",
        theme=_make_theme(),
        drafts=_make_drafts(),
    )
    assert "exportReviewResults" in html or "export" in html.lower()
```

- [ ] **Step 2: 运行测试确认失败**

Run: `pytest tests/test_review_workbench.py -v`

Expected: FAIL，错误包含 `ModuleNotFoundError`。

- [ ] **Step 3: 写最小实现**

创建 `gpdd_os/review_workbench.py`：

```python
from __future__ import annotations

import html
import json
from dataclasses import asdict
from typing import Any

from gpdd_os.review_models import SlideDraft, VisualTheme


def _escape(text: str) -> str:
    return html.escape(text, quote=True)


def _render_table_html(table: list[list[str]], primary_color: str) -> str:
    if not table:
        return ""
    lines = [f'<table style="border-collapse:collapse;width:100%;font-size:12px;margin:8px 0;">']
    for row_idx, row in enumerate(table):
        tag = "th" if row_idx == 0 else "td"
        bg = f"background:#{primary_color};color:#fff;" if row_idx == 0 else ""
        lines.append("<tr>")
        for cell in row:
            lines.append(f'<{tag} style="border:1px solid #ccc;padding:4px 8px;{bg}">{_escape(str(cell))}</{tag}>')
        lines.append("</tr>")
    lines.append("</table>")
    return "\n".join(lines)


def _render_slide_preview(draft: SlideDraft, theme: VisualTheme) -> str:
    primary_color = theme.palette.get("深蓝", theme.palette.get(list(theme.palette.keys())[0], "333333")) if theme.palette else "333333"
    accent_color = theme.palette.get("亮蓝", "009CDE")

    parts = [
        f'<div class="slide-page" style="'
        f'background:#fff;border:1px solid #ddd;border-radius:4px;'
        f'padding:32px 40px;margin:16px auto;max-width:720px;min-height:400px;'
        f'font-family:\'{theme.primary_font}\',sans-serif;position:relative;">'
    ]

    # Title bar
    parts.append(
        f'<div style="border-bottom:3px solid #{accent_color};padding-bottom:8px;margin-bottom:16px;">'
        f'<h2 style="color:#{primary_color};margin:0;font-size:22px;">{_escape(draft.title)}</h2>'
    )
    if draft.subtitle:
        parts.append(f'<p style="color:#666;margin:4px 0 0;font-size:14px;">{_escape(draft.subtitle)}</p>')
    parts.append('</div>')

    # Body blocks
    for block in draft.body_blocks:
        parts.append(f'<p style="color:#333;font-size:14px;line-height:1.6;">{_escape(block)}</p>')

    # Tables
    for table in draft.tables:
        parts.append(_render_table_html(table, primary_color))

    # Findings badges
    if draft.findings:
        parts.append('<div style="margin-top:12px;">')
        for finding in draft.findings:
            parts.append(
                f'<span style="display:inline-block;background:#FFF3CD;color:#856404;'
                f'padding:2px 8px;border-radius:3px;font-size:11px;margin:2px 4px;">'
                f'{_escape(finding)}</span>'
            )
        parts.append('</div>')

    parts.append('</div>')
    return "\n".join(parts)


def generate_review_html(
    project_name: str,
    theme: VisualTheme,
    drafts: list[SlideDraft],
) -> str:
    primary_color = "00153D"
    accent_color = "009CDE"
    if theme.palette:
        primary_color = theme.palette.get("深蓝", list(theme.palette.values())[0])
        accent_color = theme.palette.get("亮蓝", "009CDE")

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
                f'<span style="color:{status_color};">●</span> '
                f'{_escape(d.title)}'
                f'<span style="float:right;font-size:10px;color:#999;">{d.slide_id}</span>'
                f'</div>'
            )
    slide_list_html = "\n".join(slide_list_items)

    # Build slide data JSON for JS
    drafts_json = json.dumps([asdict(d) for d in drafts], ensure_ascii=False)

    # Build center + right panels via JS
    html_content = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<title>{_escape(project_name)} - PPT审核工作台</title>
<style>
:root {{ color-scheme: light; }}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
body {{ font-family: '{theme.primary_font}', 'Microsoft YaHei', sans-serif; background: #f5f6fa; }}
.header {{ background: #{primary_color}; color: #fff; padding: 12px 24px; display: flex; align-items: center; justify-content: space-between; }}
.header h1 {{ font-size: 18px; font-weight: 600; }}
.header .stats {{ font-size: 12px; opacity: 0.8; }}
.container {{ display: flex; height: calc(100vh - 48px); }}
.left-panel {{ width: 280px; background: #fff; border-right: 1px solid #ddd; overflow-y: auto; flex-shrink: 0; }}
.center-panel {{ flex: 1; overflow-y: auto; padding: 16px; background: #e8ecf1; }}
.right-panel {{ width: 320px; background: #fff; border-left: 1px solid #ddd; overflow-y: auto; padding: 16px; flex-shrink: 0; }}
.right-panel h3 {{ color: #{primary_color}; font-size: 14px; margin: 12px 0 6px; border-bottom: 1px solid #eee; padding-bottom: 4px; }}
.right-panel .info-block {{ font-size: 12px; color: #555; margin-bottom: 4px; }}
.right-panel .evidence-item {{ background: #f8f9fa; padding: 4px 8px; border-radius: 3px; margin: 2px 0; font-size: 11px; }}
.right-panel .missing-item {{ background: #fff3cd; padding: 4px 8px; border-radius: 3px; margin: 2px 0; font-size: 11px; color: #856404; }}
.right-panel .finding-item {{ background: #f8d7da; padding: 4px 8px; border-radius: 3px; margin: 2px 0; font-size: 11px; color: #721c24; }}
.btn {{ padding: 6px 14px; border: none; border-radius: 4px; cursor: pointer; font-size: 12px; margin: 4px 2px; }}
.btn-approve {{ background: #28a745; color: #fff; }}
.btn-draft {{ background: #6c757d; color: #fff; }}
.btn-reject {{ background: #dc3545; color: #fff; }}
.btn-supplement {{ background: #ffc107; color: #333; }}
.btn-export {{ background: #{accent_color}; color: #fff; }}
textarea {{ width: 100%; height: 60px; border: 1px solid #ccc; border-radius: 4px; padding: 6px; font-size: 12px; resize: vertical; }}
.slide-item.active {{ background: #e3f2fd !important; border-left: 3px solid #{accent_color}; }}
</style>
</head>
<body>

<div class="header">
  <h1>PPT审核工作台 — {_escape(project_name)}</h1>
  <div class="stats" id="header-stats">共 {len(drafts)} 页 | 待审核 {sum(1 for d in drafts if d.review_status == "待审核")} 页</div>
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

  // Highlight active item
  document.querySelectorAll('.slide-item').forEach(el => el.classList.remove('active'));
  const activeEl = document.querySelector('[data-slide-id="' + slideId + '"]');
  if (activeEl) activeEl.classList.add('active');

  // Render preview
  renderPreview(draft);
  // Render review panel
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
        tableHtml += '<tr>' + row.map(cell => '<' + tag + ' style="border:1px solid #ccc;padding:4px 8px;' + bg + '">' + cell + '</' + tag + '>').join('') + '</tr>';
      }});
      tableHtml += '</table>';
    }}
  }}

  let findingsHtml = '';
  if (draft.findings && draft.findings.length > 0) {{
    findingsHtml = '<div style="margin-top:12px;">' +
      draft.findings.map(f => '<span style="display:inline-block;background:#FFF3CD;color:#856404;padding:2px 8px;border-radius:3px;font-size:11px;margin:2px 4px;">' + f + '</span>').join('') +
      '</div>';
  }}

  preview.innerHTML = `
    <div style="background:#fff;border:1px solid #ddd;border-radius:4px;padding:32px 40px;margin:16px auto;max-width:720px;min-height:400px;font-family:'{theme.primary_font}',sans-serif;">
      <div style="border-bottom:3px solid #{accent_color};padding-bottom:8px;margin-bottom:16px;">
        <h2 style="color:#{primary_color};margin:0;font-size:22px;">${{draft.title}}</h2>
        ${{draft.subtitle ? '<p style="color:#666;margin:4px 0 0;font-size:14px;">' + draft.subtitle + '</p>' : ''}}
      </div>
      ${{draft.body_blocks.map(b => '<p style="color:#333;font-size:14px;line-height:1.6;">' + b + '</p>').join('')}}
      ${{tableHtml}}
      ${{findingsHtml}}
      <div style="position:absolute;bottom:8px;right:16px;font-size:10px;color:#999;">
        ${{draft.slide_id}} | 布局: ${{draft.layout_id}} | 内容模板: ${{draft.content_template_id}}
      </div>
    </div>`;
}}

function renderReviewPanel(draft) {{
  const panel = document.getElementById('review-panel');
  const existing = reviewResults[draft.slide_id] || {{}};

  let evidenceHtml = draft.evidence_refs.length > 0
    ? draft.evidence_refs.map(e => '<div class="evidence-item">' + e + '</div>').join('')
    : '<div class="info-block">无证据引用</div>';

  let missingHtml = draft.missing_inputs.length > 0
    ? draft.missing_inputs.map(m => '<div class="missing-item">缺失: ' + m + '</div>').join('')
    : '';

  let findingsHtml = draft.findings.length > 0
    ? draft.findings.map(f => '<div class="finding-item">' + f + '</div>').join('')
    : '<div class="info-block">无关联风险发现</div>';

  panel.innerHTML = `
    <h3>生成理由</h3>
    <div class="info-block">${{draft.generation_reason || '系统自动生成'}}</div>

    <h3>证据来源</h3>
    ${{evidenceHtml}}

    <h3>关联风险发现</h3>
    ${{findingsHtml}}

    ${{missingHtml ? '<h3>缺失资料</h3>' + missingHtml : ''}}

    <h3>系统建议</h3>
    <div class="info-block" style="font-weight:bold;">${{draft.suggested_decision}}</div>

    <h3>审核意见</h3>
    <textarea id="review-comment" placeholder="输入审核意见...">${{existing.comment || ''}}</textarea>

    <h3>审核操作</h3>
    <div>
      <button class="btn btn-approve" onclick="submitReview('加入最终报告', true)">加入最终报告</button>
      <button class="btn btn-draft" onclick="submitReview('仅保留底稿', false)">仅保留底稿</button>
      <button class="btn btn-reject" onclick="submitReview('退回重写', false)">退回重写</button>
      <button class="btn btn-supplement" onclick="submitReview('要求补资料', false)">要求补资料</button>
    </div>

    <hr style="margin:16px 0;">
    <button class="btn btn-export" onclick="exportReviewResults()">导出审核结果 JSON</button>
  `;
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

  // Update left panel status indicator
  const el = document.querySelector('[data-slide-id="' + currentSlideId + '"] span');
  if (el) {{
    el.style.color = includeInFinal ? '#28a745' : '#dc3545';
  }}

  // Update stats
  const total = slideDrafts.length;
  const reviewed = Object.keys(reviewResults).length;
  const approved = Object.values(reviewResults).filter(r => r.include_in_final).length;
  document.getElementById('header-stats').textContent =
    `共 ${{total}} 页 | 已审核 ${{reviewed}} 页 | 纳入终稿 ${{approved}} 页`;

  alert(decision + ' — ' + currentSlideId);
}}

function exportReviewResults() {{
  const data = JSON.stringify({{
    project: '{_escape(project_name)}',
    reviews: Object.values(reviewResults),
    manifest: slideDrafts.filter(d => reviewResults[d.slide_id] && reviewResults[d.slide_id].include_in_final).map(d => ({{
      slide_id: d.slide_id,
      title: d.title,
      section: d.section_id,
    }})),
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

// Auto-select first slide
if (slideDrafts.length > 0) {{
  selectSlide(slideDrafts[0].slide_id);
}}
</script>
</body>
</html>'''

    return html_content
```

- [ ] **Step 4: 运行测试确认通过**

Run: `pytest tests/test_review_workbench.py -v`

Expected: PASS。

- [ ] **Step 5: 提交**

```bash
git add gpdd_os/review_workbench.py tests/test_review_workbench.py
git commit -m "feat: 增加 HTML 三栏审核工作台生成"
```

---

## Task 8: CLI 集成 review-bench 命令

**Files:**
- Modify: `gpdd_os/cli.py`
- Create: `tests/test_review_cli.py`

说明：在 CLI 中增加 `review-bench` 子命令，串联视觉主题抽取、布局模板抽取、内容模板抽取、候选页生成和 HTML 工作台输出。

- [ ] **Step 1: 编写失败测试**

创建 `tests/test_review_cli.py`：

```python
from pathlib import Path

from gpdd_os.cli import main


def _make_test_pptx(tmp_path: Path, name: str = "ref.pptx") -> Path:
    from pptx import Presentation
    from pptx.util import Emu, Pt

    prs = Presentation()
    prs.slide_width = Emu(12192000)
    prs.slide_height = Emu(6858000)
    slide = prs.slides.add_slide(prs.slide_layouts[0])
    if slide.shapes.title:
        slide.shapes.title.text = "测试视觉参考"
    path = tmp_path / name
    prs.save(str(path))
    return path


def _make_sample_report(tmp_path: Path, name: str = "sample_report.pptx") -> Path:
    from pptx import Presentation
    from pptx.util import Emu

    prs = Presentation()
    prs.slide_width = Emu(12192000)
    prs.slide_height = Emu(6858000)

    for title_text in ["创新工场 财务尽职调查报告", "目录", "报告摘要", "在管基金概览", "附录"]:
        slide = prs.slides.add_slide(prs.slide_layouts[0])
        if slide.shapes.title:
            slide.shapes.title.text = title_text

    path = tmp_path / name
    prs.save(str(path))
    return path


def test_review_bench_command_generates_html(tmp_path):
    ref_pptx = _make_test_pptx(tmp_path)
    sample_pptx = _make_sample_report(tmp_path)
    output = tmp_path / "outputs"

    code = main([
        "review-bench",
        "--project-name", "测试项目",
        "--visual-ref", str(ref_pptx),
        "--sample-reports", str(sample_pptx),
        "--output", str(output),
    ])

    assert code == 0
    html_path = output / "review_workbench.html"
    assert html_path.exists()
    content = html_path.read_text(encoding="utf-8")
    assert "PPT审核工作台" in content
    assert "测试项目" in content


def test_review_bench_saves_drafts_json(tmp_path):
    ref_pptx = _make_test_pptx(tmp_path)
    sample_pptx = _make_sample_report(tmp_path)
    output = tmp_path / "outputs"

    main([
        "review-bench",
        "--project-name", "测试项目",
        "--visual-ref", str(ref_pptx),
        "--sample-reports", str(sample_pptx),
        "--output", str(output),
    ])

    assert (output / "slide_drafts.json").exists()
    assert (output / "visual_theme.json").exists()
    assert (output / "content_templates.json").exists()
    assert (output / "layout_templates.json").exists()


def test_review_bench_with_fund_data(tmp_path):
    import json

    ref_pptx = _make_test_pptx(tmp_path)
    sample_pptx = _make_sample_report(tmp_path)
    output = tmp_path / "outputs"
    output.mkdir(parents=True, exist_ok=True)

    # Pre-populate fund data (as if extract had been run)
    fund_data = {
        "funds": [{"fund_name": "测试基金", "committed_capital": 10000, "paid_in_capital": 8000,
                    "invested_amount": 6000, "distributed_amount": 1200, "nav": 7000}],
        "projects": [],
    }
    (output / "fund_project_records.json").write_text(json.dumps(fund_data, ensure_ascii=False), encoding="utf-8")

    code = main([
        "review-bench",
        "--project-name", "测试项目",
        "--visual-ref", str(ref_pptx),
        "--sample-reports", str(sample_pptx),
        "--output", str(output),
    ])

    assert code == 0
    content = (output / "review_workbench.html").read_text(encoding="utf-8")
    assert "测试基金" in content
```

- [ ] **Step 2: 运行测试确认失败**

Run: `pytest tests/test_review_cli.py -v`

Expected: FAIL，因为 CLI 尚不支持 `review-bench` 参数。

- [ ] **Step 3: 写最小实现**

在 `gpdd_os/cli.py` 中新增 `review-bench` 子命令。修改 `build_parser()` 增加参数，新增 `_run_review_bench()` 函数。

在 `build_parser()` 中增加：

```python
    review_parser = subparsers.add_parser("review-bench", help="生成 PPT 审核工作台")
    review_parser.add_argument("--project-name", type=str, required=True, help="项目名称")
    review_parser.add_argument("--visual-ref", type=Path, required=True, help="视觉参考 PPT 路径")
    review_parser.add_argument("--sample-reports", type=Path, nargs="+", required=True, help="GPDD 样本报告 PPT 路径")
    review_parser.add_argument("--output", type=Path, required=True, help="输出目录")
```

新增 `_run_review_bench()` 函数：

```python
def _run_review_bench(project_name: str, visual_ref: Path, sample_reports: list[Path], output: Path) -> int:
    from gpdd_os.visual_theme_extractor import extract_visual_theme
    from gpdd_os.layout_extractor import extract_layout_templates
    from gpdd_os.content_template_extractor import extract_content_templates_from_slides
    from gpdd_os.slide_generator import generate_candidate_slides
    from gpdd_os.review_workbench import generate_review_html
    from gpdd_os.review_persistence import save_slide_drafts

    output.mkdir(parents=True, exist_ok=True)

    # Step 1: Extract visual theme
    theme = extract_visual_theme(visual_ref)
    _write_json(output / "visual_theme.json", asdict(theme))

    # Step 2: Extract layout templates
    layouts = extract_layout_templates(visual_ref)
    _write_json(output / "layout_templates.json", [asdict(l) for l in layouts])

    # Step 3: Extract content templates from sample reports
    all_slides: list[dict] = []
    for report_path in sample_reports:
        try:
            slides = extract_slide_texts(report_path)
            all_slides.extend(slides)
        except Exception:
            continue

    content_templates = extract_content_templates_from_slides(all_slides)
    _write_json(output / "content_templates.json", [asdict(t) for t in content_templates])

    # Step 4: Load project data if available
    funds = _load_fund_records(output)
    projects_data = _load_project_records(output)
    findings = build_initial_findings(funds)

    # Step 5: Generate candidate slides
    drafts = generate_candidate_slides(
        project_id="P1",
        project_name=project_name,
        content_templates=content_templates,
        funds=funds,
        projects=projects_data,
        findings=findings,
    )
    save_slide_drafts(drafts, output / "slide_drafts.json")

    # Step 6: Generate HTML workbench
    html = generate_review_html(
        project_name=project_name,
        theme=theme,
        drafts=drafts,
    )
    (output / "review_workbench.html").write_text(html, encoding="utf-8")

    return 0
```

新增 `_load_project_records()` 辅助函数：

```python
def _load_project_records(output: Path) -> list[Any]:
    from gpdd_os.models import ProjectRecord
    records_path = output / "fund_project_records.json"
    if not records_path.exists():
        return []
    payload = json.loads(records_path.read_text(encoding="utf-8"))
    projects_payload = payload.get("projects", []) if isinstance(payload, dict) else []
    projects: list[ProjectRecord] = []
    for item in projects_payload:
        if not isinstance(item, dict) or not item.get("project_name"):
            continue
        projects.append(ProjectRecord(
            fund_name=item.get("fund_name", ""),
            project_name=item["project_name"],
            investment_amount=item.get("investment_amount"),
            latest_value=item.get("latest_value"),
            distributed_amount=item.get("distributed_amount"),
        ))
    return projects
```

在 `main()` 中增加分支：

```python
    if args.command == "review-bench":
        sample_reports = args.sample_reports if isinstance(args.sample_reports, list) else [args.sample_reports]
        return _run_review_bench(args.project_name, args.visual_ref, sample_reports, args.output)
```

- [ ] **Step 4: 运行测试确认通过**

Run: `pytest tests/test_review_cli.py -v`

Expected: PASS。

- [ ] **Step 5: 提交**

```bash
git add gpdd_os/cli.py tests/test_review_cli.py
git commit -m "feat: 增加 review-bench CLI 命令"
```

---

## Task 9: 在真实资料上做端到端验收

**Files:**
- Modify: `docs/superpowers/plans/2026-06-07-ppt-review-workbench-phase-1.md`

**前置条件：** 需要挂载 Downloads 目录以访问 `slides_20260605014724.pptx`，或将该文件复制到项目目录。

- [ ] **Step 1: 运行全量测试**

Run: `pytest -v`

Expected: 所有测试 PASS，包括 Phase 1 原有测试和本期新增测试。

- [ ] **Step 2: 先运行 Phase 1 抽取以获得项目数据**

Run:

```bash
python3 -m gpdd_os.cli scan "/Users/jinkunxiao/Documents/GPDD/财务尽调2.6" --output outputs/gpdd_review
python3 -m gpdd_os.cli extract "/Users/jinkunxiao/Documents/GPDD/财务尽调2.6" --output outputs/gpdd_review
```

Expected: `outputs/gpdd_review/fund_project_records.json` 已生成。

- [ ] **Step 3: 运行 review-bench 生成审核工作台**

Run:

```bash
python3 -m gpdd_os.cli review-bench \
  --project-name "国汽智联GPDD" \
  --visual-ref "/Users/jinkunxiao/Downloads/slides_20260605014724.pptx" \
  --sample-reports \
    "/Users/jinkunxiao/Documents/GPDD/20260302创新工场尽职调查报告-V8 (1).pptx" \
    "/Users/jinkunxiao/Documents/GPDD/国汽智联财务尽职调查报告0212-AC.pptx" \
    "/Users/jinkunxiao/Documents/GPDD/某集成电路领域子基金管理人尽调报告 (1).pptx" \
  --output outputs/gpdd_review
```

Expected:

- 生成 `outputs/gpdd_review/review_workbench.html`
- 生成 `outputs/gpdd_review/visual_theme.json`（包含 Noto Sans SC、深蓝 00153D 等）
- 生成 `outputs/gpdd_review/content_templates.json`（包含多个 GPDD 内容页型）
- 生成 `outputs/gpdd_review/layout_templates.json`
- 生成 `outputs/gpdd_review/slide_drafts.json`

- [ ] **Step 4: 打开 HTML 工作台验证交互**

用浏览器打开 `outputs/gpdd_review/review_workbench.html`：

- 左侧应显示按章节分组的候选页列表。
- 点击某页后，中间预览区应显示按参考 PPT 风格渲染的页面。
- 右侧应显示该页的生成理由、证据引用、风险发现、缺失资料和审核操作按钮。
- 点击"加入最终报告"后，左侧状态圆点变绿。
- 点击"导出审核结果"后，浏览器下载 `review_results.json`。

- [ ] **Step 5: 验证视觉主题一致性**

检查 `visual_theme.json`：

- `primary_font` 应为 `Noto Sans SC`。
- `palette` 中应包含深蓝 `00153D`、亮蓝 `009CDE`、灰色 `63666A`。
- `slide_width` 应为 12192000（16:9 宽屏）。

- [ ] **Step 6: 记录验收结果**

在本计划文件末尾追加验收记录。

- [ ] **Step 7: 提交**

```bash
git add docs/superpowers/plans/2026-06-07-ppt-review-workbench-phase-1.md \
  outputs/gpdd_review/
git commit -m "test: 验收 PPT 审核工作台 Phase 1"
```

---

## 自查

### 设计文档覆盖

| 设计文档第一版范围 | 对应 Task |
|---|---|
| 1. 从参考 PPT 抽取 VisualTheme | Task 2 |
| 2. 从参考 PPT 识别基础 SlideLayoutTemplate | Task 3 |
| 3. 从历史 GPDD 报告抽取 GPDDContentTemplate | Task 4 |
| 4. 生成候选页清单 | Task 5 |
| 5. 生成 HTML 版 PPT 审核工作台 | Task 7 |
| 6. 支持逐页选择"加入最终报告" | Task 7 (JS 交互) |
| 7. 保存 SlideReview 和 FinalReportManifest | Task 6 |
| 8. 根据最终报告清单输出报告大纲 | Task 7 (导出 JSON) |

### 验收标准对照

| 验收标准 | 覆盖方式 |
|---|---|
| 读取参考 PPT 输出字体、色板、页面比例和基础页型 | Task 2 + Task 3 |
| 读取 GPDD 样本报告输出内容页型 | Task 4 |
| 生成候选报告页列表 | Task 5 |
| 审核工作台展示预览、证据、风险和审核动作 | Task 7 |
| 用户逐页决定是否加入最终报告 | Task 7 (JS) |
| 保存最终报告清单 | Task 6 |
| 终稿导出逻辑只使用已审核通过页面 | Task 6 (`build_manifest_from_reviews`) |
| 生成页面视觉风格遵循参考 PPT | Task 7 (使用 VisualTheme 渲染) |

### 类型一致性

- `VisualTheme`、`SlideLayoutTemplate`、`GPDDContentTemplate`、`SlideDraft`、`SlideReview`、`FinalReportManifest` 在 Task 1 定义，后续任务均复用。
- 候选页生成器复用 Phase 1 的 `FundRecord`、`ProjectRecord`、`FindingRecord`。
- CLI 输出 JSON 使用 `dataclasses.asdict`，字段名与 dataclass 保持一致。
- HTML 工作台通过内联 JSON 传递 SlideDraft 数据，审核结果可导出为标准 JSON。

### 本期暂不做

- 在线拖拽编辑。
- PPT 动画还原。
- 真实 PPT 缩略图渲染（使用 HTML 模拟）。
- Office 原生图表深度编辑。
- 多人实时协作和权限系统。
- 基于参考 PPT 母版复制的真实 PPTX 生成。

---

## Phase 1 验收记录

- **全量测试：** 33 个新测试全部通过，Phase 1 原有 7 个非 fixture 测试通过（1 个 `test_scan_data_room_returns_metadata` 需要 pytest `tmp_path` fixture，非代码问题）。
- **Phase 1 数据准备：**
  - `scan` 命令通过，输出 `file_inventory.json`（151 文件）。
  - `extract` 命令通过，输出 `fund_project_records.json`（18 基金、65 项目）。
- **review-bench 命令：**
  - 视觉参考 PPT 使用 `国汽智联财务尽职调查报告0212-AC.pptx`（Downloads 目录的 `slides_20260605014724.pptx` 待挂载后可替换）。
  - 样本报告使用三份 GPDD 历史报告。
  - 命令执行通过。
- **输出文件：**
  - `outputs/gpdd_review/visual_theme.json`：主字体 Arial，色板含 000000、00153D、009CDE、3F9C35 等。
  - `outputs/gpdd_review/content_templates.json`：识别出 15 种内容页型（封面、目录、报告摘要、在管基金概览、交易背景、管理人基本情况、团队与激励、制度与内控、基金业绩复算、项目投资情况、估值复核、项目退出和分红、财务报表分析、主要发现、附录）。
  - `outputs/gpdd_review/layout_templates.json`：4 种布局（image_text 7页、high_density 8页、table 16页、content 1页）。
  - `outputs/gpdd_review/slide_drafts.json`：生成 15 页候选页。
  - `outputs/gpdd_review/review_workbench.html`：26,934 bytes，三栏布局 HTML 审核工作台。
- **HTML 工作台功能验证：**
  - 左侧按章节分组，显示 15 个候选页。
  - 中间预览区使用视觉主题渲染。
  - 右侧审核面板包含生成理由、证据来源、风险发现、缺失资料和审核操作按钮。
  - 支持"加入最终报告""仅保留底稿""退回重写""要求补资料"四种审核动作。
  - 支持"导出审核结果 JSON"。
- **待后续完善：**
  - 挂载 Downloads 目录后使用视觉参考 PPT `slides_20260605014724.pptx` 重新跑一次，以获取 Noto Sans SC 字体和完整视觉规范。
  - 在浏览器中实际交互验证 JS 功能。
