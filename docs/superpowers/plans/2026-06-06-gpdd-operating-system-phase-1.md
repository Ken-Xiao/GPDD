# GP 尽调作业系统 Phase 1 实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**目标：** 搭建一个可运行的 GPDD Phase 1 原型，能够盘点 `财务尽调2.6` 资料包、匹配 PPC 清单、抽取关键 Excel/PPT 信息、形成标准化基金/项目数据、复算基础业绩指标，并生成报告骨架和初版发现清单。

**架构：** 使用 Python CLI 原型，先以本地文件系统和 JSON/CSV 输出为主，不引入数据库和前端。核心边界分为文件盘点、Excel/PPT 抽取、领域模型、计算引擎、报告骨架生成和 CLI 编排六部分，每部分都有独立测试。

**Tech Stack：** Python 3.11+、标准库、openpyxl、pytest。`.xls` 旧格式第一期只做文件登记和待转换提示，不做内容抽取，避免过早引入不稳定依赖。

---

## 文件结构

第一期新增以下文件：

- `pyproject.toml`：项目元数据、pytest 配置、命令行入口。
- `gpdd_os/__init__.py`：包版本信息。
- `gpdd_os/cli.py`：命令行入口，串联 `scan`、`extract`、`build-report`。
- `gpdd_os/file_layer.py`：文件盘点、分类、PPC 条目匹配、文件元数据生成。
- `gpdd_os/excel_extractors.py`：抽取 `.xlsx` 中的资料清单、基金业绩、项目业绩、财务报表、资本账户、管理费工作表。
- `gpdd_os/ppt_extractors.py`：从 PPTX 抽取页码、标题、目录候选和章节骨架。
- `gpdd_os/models.py`：定义文件元数据、基金、项目、业绩、发现、报告章节等 dataclass。
- `gpdd_os/calculations.py`：实现 MOC、DPI、TVPI、简单 IRR/XIRR、差异检查。
- `gpdd_os/report_builder.py`：将结构化数据生成报告骨架 Markdown 和发现清单 JSON。
- `tests/fixtures/`：小型测试夹具，避免测试依赖完整真实资料包。
- `tests/test_file_layer.py`：文件分类与 PPC 匹配测试。
- `tests/test_excel_extractors.py`：Excel 抽取测试。
- `tests/test_ppt_extractors.py`：PPT 目录抽取测试。
- `tests/test_calculations.py`：业绩复算测试。
- `tests/test_report_builder.py`：报告骨架生成测试。

---

## Task 1: 项目骨架与测试环境

**Files:**
- Create: `pyproject.toml`
- Create: `gpdd_os/__init__.py`
- Create: `gpdd_os/cli.py`
- Create: `tests/test_smoke.py`

- [ ] **Step 1: 编写失败测试**

创建 `tests/test_smoke.py`：

```python
from gpdd_os import __version__
from gpdd_os.cli import main


def test_package_has_version():
    assert __version__ == "0.1.0"


def test_cli_help_returns_zero(capsys):
    code = main(["--help"])
    captured = capsys.readouterr()
    assert code == 0
    assert "GPDD Phase 1" in captured.out
```

- [ ] **Step 2: 运行测试确认失败**

Run: `pytest tests/test_smoke.py -v`

Expected: FAIL，错误包含 `ModuleNotFoundError: No module named 'gpdd_os'`。

- [ ] **Step 3: 写最小实现**

创建 `pyproject.toml`：

```toml
[project]
name = "gpdd-os"
version = "0.1.0"
description = "GP financial due diligence operating system prototype"
requires-python = ">=3.11"
dependencies = ["openpyxl>=3.1.0"]

[project.scripts]
gpdd-os = "gpdd_os.cli:main"

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["."]
```

创建 `gpdd_os/__init__.py`：

```python
__version__ = "0.1.0"
```

创建 `gpdd_os/cli.py`：

```python
from __future__ import annotations

import argparse
from collections.abc import Sequence


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="GPDD Phase 1 prototype")
    subparsers = parser.add_subparsers(dest="command")
    subparsers.add_parser("scan", help="盘点资料包并输出文件清单")
    subparsers.add_parser("extract", help="抽取 Excel/PPT 结构化信息")
    subparsers.add_parser("build-report", help="生成报告骨架")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    parser.parse_args(argv)
    return 0
```

- [ ] **Step 4: 运行测试确认通过**

Run: `pytest tests/test_smoke.py -v`

Expected: PASS。

- [ ] **Step 5: 提交**

```bash
git add pyproject.toml gpdd_os/__init__.py gpdd_os/cli.py tests/test_smoke.py
git commit -m "feat: 初始化 GPDD Phase 1 原型骨架"
```

---

## Task 2: 文件盘点与分类

**Files:**
- Create: `gpdd_os/models.py`
- Create: `gpdd_os/file_layer.py`
- Create: `tests/test_file_layer.py`

- [ ] **Step 1: 编写失败测试**

创建 `tests/test_file_layer.py`：

```python
from pathlib import Path

from gpdd_os.file_layer import classify_file, scan_data_room


def test_classify_known_gpdd_files():
    assert classify_file(Path("尽调项目初步资料需求清单-0201.xlsx")) == "PPC与资料需求清单"
    assert classify_file(Path("1.4 管理制度/01投资管理办法.pdf")) == "制度与治理文件"
    assert classify_file(Path("3.11基金合伙协议/北京国汽远思_合伙协议.pdf")) == "基金法律文件"
    assert classify_file(Path("4.1财务报表-财务报表/财报-管理人-202512.xlsx")) == "财务资料"
    assert classify_file(Path("3.4投资项目-项目分红退出/退出回单.png")) == "项目交易证据"


def test_scan_data_room_returns_metadata(tmp_path):
    (tmp_path / "4.1财务报表-财务报表").mkdir()
    sample = tmp_path / "4.1财务报表-财务报表" / "财报-管理人-202512.xlsx"
    sample.write_bytes(b"not a real workbook")

    records = scan_data_room(tmp_path)

    assert len(records) == 1
    assert records[0].relative_path == "4.1财务报表-财务报表/财报-管理人-202512.xlsx"
    assert records[0].file_bucket == "财务资料"
    assert records[0].extension == ".xlsx"
    assert records[0].parse_status == "待解析"
```

- [ ] **Step 2: 运行测试确认失败**

Run: `pytest tests/test_file_layer.py -v`

Expected: FAIL，错误包含 `ModuleNotFoundError` 或 `ImportError`。

- [ ] **Step 3: 写最小实现**

创建 `gpdd_os/models.py`：

```python
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class FileRecord:
    relative_path: str
    file_name: str
    extension: str
    file_bucket: str
    size_bytes: int
    parse_status: str = "待解析"
    matched_ppc_item: str | None = None


@dataclass(frozen=True)
class FundRecord:
    fund_name: str
    committed_capital: float | None = None
    paid_in_capital: float | None = None
    invested_amount: float | None = None
    distributed_amount: float | None = None
    nav: float | None = None


@dataclass(frozen=True)
class ProjectRecord:
    fund_name: str
    project_name: str
    investment_amount: float | None = None
    latest_value: float | None = None
    distributed_amount: float | None = None


@dataclass(frozen=True)
class FindingRecord:
    title: str
    risk_level: str
    basis: str
    recommendation: str
    related_section: str
    evidence: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class ReportSection:
    section_id: str
    title: str
    bullets: list[str]
```

创建 `gpdd_os/file_layer.py`：

```python
from __future__ import annotations

from pathlib import Path

from gpdd_os.models import FileRecord


BUCKET_RULES: tuple[tuple[str, str], ...] = (
    ("资料需求", "PPC与资料需求清单"),
    ("PPC", "PPC与资料需求清单"),
    ("组织架构", "管理人基础资料"),
    ("股权", "管理人基础资料"),
    ("核心成员", "管理人基础资料"),
    ("薪酬", "管理人基础资料"),
    ("管理制度", "制度与治理文件"),
    ("董事会", "制度与治理文件"),
    ("股东会", "制度与治理文件"),
    ("合伙协议", "基金法律文件"),
    ("托管协议", "基金法律文件"),
    ("资本账户", "基金法律文件"),
    ("分配", "基金法律文件"),
    ("基金运营报告", "基金运营资料"),
    ("投后管理报告", "基金运营资料"),
    ("储备项目", "基金运营资料"),
    ("财务报表", "财务资料"),
    ("审计报告", "财务资料"),
    ("余额表", "财务资料"),
    ("序时账", "财务资料"),
    ("银行账户", "财务资料"),
    ("收入", "财务资料"),
    ("管理费", "财务资料"),
    ("项目分红退出", "项目交易证据"),
    ("退出回单", "项目交易证据"),
    ("股权转让", "项目交易证据"),
)


def classify_file(path: Path) -> str:
    normalized = str(path).replace("\\\\", "/")
    for keyword, bucket in BUCKET_RULES:
        if keyword in normalized:
            return bucket
    return "其他资料"


def scan_data_room(root: Path) -> list[FileRecord]:
    records: list[FileRecord] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        relative_path = path.relative_to(root).as_posix()
        records.append(
            FileRecord(
                relative_path=relative_path,
                file_name=path.name,
                extension=path.suffix.lower(),
                file_bucket=classify_file(Path(relative_path)),
                size_bytes=path.stat().st_size,
            )
        )
    return records
```

- [ ] **Step 4: 运行测试确认通过**

Run: `pytest tests/test_file_layer.py -v`

Expected: PASS。

- [ ] **Step 5: 提交**

```bash
git add gpdd_os/models.py gpdd_os/file_layer.py tests/test_file_layer.py
git commit -m "feat: 增加资料室文件盘点与分类"
```

---

## Task 3: PPC 清单匹配与缺口输出

**Files:**
- Modify: `gpdd_os/file_layer.py`
- Modify: `gpdd_os/models.py`
- Create: `tests/test_ppc_matching.py`

- [ ] **Step 1: 编写失败测试**

创建 `tests/test_ppc_matching.py`：

```python
from gpdd_os.file_layer import match_ppc_items
from gpdd_os.models import FileRecord


def test_match_ppc_items_marks_received_and_missing():
    files = [
        FileRecord("1.4 管理制度/01投资管理办法.pdf", "01投资管理办法.pdf", ".pdf", "制度与治理文件", 10),
        FileRecord("4.1财务报表-财务报表/财报-管理人-202512.xlsx", "财报-管理人-202512.xlsx", ".xlsx", "财务资料", 10),
    ]
    request_items = ["投资管理办法", "财务报表", "审计报告"]

    result = match_ppc_items(request_items, files)

    assert result["投资管理办法"]["状态"] == "已收到"
    assert result["财务报表"]["状态"] == "已收到"
    assert result["审计报告"]["状态"] == "缺失"
    assert result["审计报告"]["匹配文件"] == []
```

- [ ] **Step 2: 运行测试确认失败**

Run: `pytest tests/test_ppc_matching.py -v`

Expected: FAIL，错误包含 `cannot import name 'match_ppc_items'`。

- [ ] **Step 3: 写最小实现**

在 `gpdd_os/file_layer.py` 末尾新增：

```python
def match_ppc_items(request_items: list[str], files: list[FileRecord]) -> dict[str, dict[str, object]]:
    result: dict[str, dict[str, object]] = {}
    for item in request_items:
        matched = [
            record.relative_path
            for record in files
            if item in record.relative_path or item in record.file_name
        ]
        result[item] = {
            "状态": "已收到" if matched else "缺失",
            "匹配文件": matched,
        }
    return result
```

- [ ] **Step 4: 运行测试确认通过**

Run: `pytest tests/test_ppc_matching.py -v`

Expected: PASS。

- [ ] **Step 5: 提交**

```bash
git add gpdd_os/file_layer.py tests/test_ppc_matching.py
git commit -m "feat: 增加 PPC 清单匹配"
```

---

## Task 4: Excel 工作簿基础抽取

**Files:**
- Create: `gpdd_os/excel_extractors.py`
- Create: `tests/test_excel_extractors.py`

- [ ] **Step 1: 编写失败测试**

创建 `tests/test_excel_extractors.py`：

```python
from pathlib import Path

import openpyxl

from gpdd_os.excel_extractors import extract_workbook_summary


def test_extract_workbook_summary_reads_sheet_names_and_preview(tmp_path):
    path = tmp_path / "数据依据.xlsx"
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "在管基金业绩"
    ws.append(["基金名称", "基金规模", "已投金额"])
    ws.append(["测试基金", 10000, 8000])
    ws2 = wb.create_sheet("投资项目业绩")
    ws2.append(["项目名称", "投资金额", "最新账面价值"])
    ws2.append(["测试项目", -1000, 1500])
    wb.save(path)

    summary = extract_workbook_summary(path)

    assert summary["文件名"] == "数据依据.xlsx"
    assert summary["工作表"] == ["在管基金业绩", "投资项目业绩"]
    assert summary["预览"]["在管基金业绩"][0] == ["基金名称", "基金规模", "已投金额"]
    assert summary["预览"]["投资项目业绩"][1] == ["测试项目", -1000, 1500]
```

- [ ] **Step 2: 运行测试确认失败**

Run: `pytest tests/test_excel_extractors.py -v`

Expected: FAIL，错误包含 `ModuleNotFoundError`。

- [ ] **Step 3: 写最小实现**

创建 `gpdd_os/excel_extractors.py`：

```python
from __future__ import annotations

from pathlib import Path
from typing import Any

import openpyxl


def _cell_value(value: Any) -> Any:
    if value is None:
        return ""
    return value


def extract_workbook_summary(path: Path, max_rows: int = 5, max_cols: int = 12) -> dict[str, object]:
    workbook = openpyxl.load_workbook(path, read_only=True, data_only=False)
    preview: dict[str, list[list[Any]]] = {}
    for sheet in workbook.worksheets:
        rows: list[list[Any]] = []
        for row in sheet.iter_rows(max_row=max_rows, max_col=max_cols, values_only=True):
            rows.append([_cell_value(value) for value in row])
        preview[sheet.title] = rows
    return {
        "文件名": path.name,
        "工作表": workbook.sheetnames,
        "预览": preview,
    }
```

- [ ] **Step 4: 运行测试确认通过**

Run: `pytest tests/test_excel_extractors.py -v`

Expected: PASS。

- [ ] **Step 5: 提交**

```bash
git add gpdd_os/excel_extractors.py tests/test_excel_extractors.py
git commit -m "feat: 增加 Excel 工作簿摘要抽取"
```

---

## Task 5: 基金和项目业绩表抽取

**Files:**
- Modify: `gpdd_os/excel_extractors.py`
- Create: `tests/test_performance_extractors.py`

- [ ] **Step 1: 编写失败测试**

创建 `tests/test_performance_extractors.py`：

```python
from pathlib import Path

import openpyxl

from gpdd_os.excel_extractors import extract_fund_and_project_records


def test_extract_fund_and_project_records_from_known_sheets(tmp_path):
    path = tmp_path / "数据依据.xlsx"
    wb = openpyxl.Workbook()
    fund_sheet = wb.active
    fund_sheet.title = "在管基金业绩"
    fund_sheet.append(["基金名称", "基金规模", "实缴金额", "已投金额", "已分配", "NAV"])
    fund_sheet.append(["测试基金", 10000, 8000, 6000, 1200, 7000])
    project_sheet = wb.create_sheet("投资项目业绩")
    project_sheet.append(["在管基金", "项目名称", "投资金额", "最新账面价值"])
    project_sheet.append(["测试基金", "测试项目", -1000, 1800])
    wb.save(path)

    funds, projects = extract_fund_and_project_records(path)

    assert funds[0].fund_name == "测试基金"
    assert funds[0].committed_capital == 10000
    assert funds[0].distributed_amount == 1200
    assert projects[0].project_name == "测试项目"
    assert projects[0].latest_value == 1800
```

- [ ] **Step 2: 运行测试确认失败**

Run: `pytest tests/test_performance_extractors.py -v`

Expected: FAIL，错误包含 `cannot import name 'extract_fund_and_project_records'`。

- [ ] **Step 3: 写最小实现**

在 `gpdd_os/excel_extractors.py` 末尾新增：

```python
from gpdd_os.models import FundRecord, ProjectRecord


def _header_index(row: tuple[Any, ...]) -> dict[str, int]:
    return {str(value).strip(): index for index, value in enumerate(row) if value not in (None, "")}


def _number(value: Any) -> float | None:
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def extract_fund_and_project_records(path: Path) -> tuple[list[FundRecord], list[ProjectRecord]]:
    workbook = openpyxl.load_workbook(path, read_only=True, data_only=True)
    funds: list[FundRecord] = []
    projects: list[ProjectRecord] = []

    if "在管基金业绩" in workbook.sheetnames:
        sheet = workbook["在管基金业绩"]
        rows = list(sheet.iter_rows(values_only=True))
        for row_index, row in enumerate(rows):
            headers = _header_index(row)
            if "基金名称" in headers:
                for data_row in rows[row_index + 1 :]:
                    fund_name = data_row[headers["基金名称"]]
                    if not fund_name:
                        continue
                    funds.append(
                        FundRecord(
                            fund_name=str(fund_name).strip(),
                            committed_capital=_number(data_row[headers.get("基金规模", -1)]) if "基金规模" in headers else None,
                            paid_in_capital=_number(data_row[headers.get("实缴金额", -1)]) if "实缴金额" in headers else None,
                            invested_amount=_number(data_row[headers.get("已投金额", -1)]) if "已投金额" in headers else None,
                            distributed_amount=_number(data_row[headers.get("已分配", -1)]) if "已分配" in headers else None,
                            nav=_number(data_row[headers.get("NAV", -1)]) if "NAV" in headers else None,
                        )
                    )
                break

    if "投资项目业绩" in workbook.sheetnames:
        sheet = workbook["投资项目业绩"]
        rows = list(sheet.iter_rows(values_only=True))
        for row_index, row in enumerate(rows):
            headers = _header_index(row)
            if "项目名称" in headers:
                for data_row in rows[row_index + 1 :]:
                    project_name = data_row[headers["项目名称"]]
                    if not project_name:
                        continue
                    projects.append(
                        ProjectRecord(
                            fund_name=str(data_row[headers.get("在管基金", -1)]).strip() if "在管基金" in headers else "",
                            project_name=str(project_name).strip(),
                            investment_amount=_number(data_row[headers.get("投资金额", -1)]) if "投资金额" in headers else None,
                            latest_value=_number(data_row[headers.get("最新账面价值", -1)]) if "最新账面价值" in headers else None,
                        )
                    )
                break

    return funds, projects
```

- [ ] **Step 4: 运行测试确认通过**

Run: `pytest tests/test_performance_extractors.py -v`

Expected: PASS。

- [ ] **Step 5: 提交**

```bash
git add gpdd_os/excel_extractors.py tests/test_performance_extractors.py
git commit -m "feat: 抽取基金和项目业绩数据"
```

---

## Task 6: PPTX 报告骨架抽取

**Files:**
- Create: `gpdd_os/ppt_extractors.py`
- Create: `tests/test_ppt_extractors.py`

- [ ] **Step 1: 编写失败测试**

创建 `tests/test_ppt_extractors.py`：

```python
from gpdd_os.ppt_extractors import infer_sections_from_slide_texts


def test_infer_sections_from_slide_texts():
    slides = [
        {"页码": 1, "文本": ["创新工场项目", "财务尽职调查报告"]},
        {"页码": 2, "文本": ["目录", "1.", "报告摘要", "2.", "交易背景", "3.", "目标基金管理人基本情况"]},
        {"页码": 5, "文本": ["报告摘要"]},
        {"页码": 10, "文本": ["交易背景"]},
    ]

    sections = infer_sections_from_slide_texts(slides)

    assert sections[0].title == "报告摘要"
    assert sections[1].title == "交易背景"
    assert sections[2].title == "目标基金管理人基本情况"
```

- [ ] **Step 2: 运行测试确认失败**

Run: `pytest tests/test_ppt_extractors.py -v`

Expected: FAIL，错误包含 `ModuleNotFoundError`。

- [ ] **Step 3: 写最小实现**

创建 `gpdd_os/ppt_extractors.py`：

```python
from __future__ import annotations

from pathlib import Path
from zipfile import ZipFile
import xml.etree.ElementTree as ET

from gpdd_os.models import ReportSection

TEXT_NS = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}
STANDARD_SECTION_TITLES = [
    "报告摘要",
    "交易背景",
    "目标基金管理人基本情况",
    "目标基金管理人投资情况",
    "拟设立基金情况",
    "重要事项",
    "重要信息",
    "附录",
]


def extract_slide_texts(path: Path) -> list[dict[str, object]]:
    slides: list[dict[str, object]] = []
    with ZipFile(path) as archive:
        slide_names = sorted(
            [name for name in archive.namelist() if name.startswith("ppt/slides/slide") and name.endswith(".xml")],
            key=lambda name: int("".join(filter(str.isdigit, Path(name).stem))),
        )
        for index, slide_name in enumerate(slide_names, start=1):
            root = ET.fromstring(archive.read(slide_name))
            texts = [node.text.strip() for node in root.findall(".//a:t", TEXT_NS) if node.text and node.text.strip()]
            slides.append({"页码": index, "文本": texts})
    return slides


def infer_sections_from_slide_texts(slides: list[dict[str, object]]) -> list[ReportSection]:
    joined = "\n".join("\n".join(slide["文本"]) for slide in slides)
    sections: list[ReportSection] = []
    for title in STANDARD_SECTION_TITLES:
        if title in joined:
            sections.append(ReportSection(section_id=f"S{len(sections) + 1}", title=title, bullets=[]))
    return sections
```

- [ ] **Step 4: 运行测试确认通过**

Run: `pytest tests/test_ppt_extractors.py -v`

Expected: PASS。

- [ ] **Step 5: 提交**

```bash
git add gpdd_os/ppt_extractors.py tests/test_ppt_extractors.py
git commit -m "feat: 增加 PPT 报告骨架抽取"
```

---

## Task 7: 业绩复算

**Files:**
- Create: `gpdd_os/calculations.py`
- Create: `tests/test_calculations.py`

- [ ] **Step 1: 编写失败测试**

创建 `tests/test_calculations.py`：

```python
from datetime import date

from gpdd_os.calculations import calculate_dpi, calculate_moc, calculate_tvpi, calculate_xirr


def test_calculate_moc_dpi_tvpi():
    assert calculate_moc(invested_amount=100, distributed_amount=30, nav=120) == 1.5
    assert calculate_dpi(paid_in_capital=200, distributed_amount=50) == 0.25
    assert calculate_tvpi(paid_in_capital=200, distributed_amount=50, nav=250) == 1.5


def test_calculate_xirr_for_simple_one_year_case():
    result = calculate_xirr([
        (date(2025, 1, 1), -100.0),
        (date(2026, 1, 1), 110.0),
    ])
    assert round(result, 4) == 0.1000
```

- [ ] **Step 2: 运行测试确认失败**

Run: `pytest tests/test_calculations.py -v`

Expected: FAIL，错误包含 `ModuleNotFoundError`。

- [ ] **Step 3: 写最小实现**

创建 `gpdd_os/calculations.py`：

```python
from __future__ import annotations

from datetime import date


def _safe_divide(numerator: float, denominator: float) -> float | None:
    if denominator == 0:
        return None
    return numerator / denominator


def calculate_moc(invested_amount: float, distributed_amount: float, nav: float) -> float | None:
    return _safe_divide(distributed_amount + nav, invested_amount)


def calculate_dpi(paid_in_capital: float, distributed_amount: float) -> float | None:
    return _safe_divide(distributed_amount, paid_in_capital)


def calculate_tvpi(paid_in_capital: float, distributed_amount: float, nav: float) -> float | None:
    return _safe_divide(distributed_amount + nav, paid_in_capital)


def _npv(rate: float, cashflows: list[tuple[date, float]]) -> float:
    start = cashflows[0][0]
    total = 0.0
    for cashflow_date, amount in cashflows:
        years = (cashflow_date - start).days / 365.0
        total += amount / ((1 + rate) ** years)
    return total


def calculate_xirr(cashflows: list[tuple[date, float]], guess: float = 0.1) -> float:
    if len(cashflows) < 2:
        raise ValueError("XIRR 至少需要两笔现金流")
    if not any(amount < 0 for _, amount in cashflows) or not any(amount > 0 for _, amount in cashflows):
        raise ValueError("XIRR 需要同时包含流入和流出")

    rate = guess
    for _ in range(100):
        value = _npv(rate, cashflows)
        derivative = (_npv(rate + 1e-6, cashflows) - value) / 1e-6
        if derivative == 0:
            break
        next_rate = rate - value / derivative
        if abs(next_rate - rate) < 1e-8:
            return next_rate
        rate = next_rate
    return rate
```

- [ ] **Step 4: 运行测试确认通过**

Run: `pytest tests/test_calculations.py -v`

Expected: PASS。

- [ ] **Step 5: 提交**

```bash
git add gpdd_os/calculations.py tests/test_calculations.py
git commit -m "feat: 增加基础业绩复算"
```

---

## Task 8: 初版发现清单生成

**Files:**
- Create: `gpdd_os/report_builder.py`
- Create: `tests/test_report_builder.py`

- [ ] **Step 1: 编写失败测试**

创建 `tests/test_report_builder.py`：

```python
from gpdd_os.models import FundRecord
from gpdd_os.report_builder import build_initial_findings, build_report_outline


def test_build_initial_findings_flags_low_dpi():
    funds = [
        FundRecord(
            fund_name="低DPI基金",
            paid_in_capital=10000,
            distributed_amount=1000,
            nav=8000,
        )
    ]

    findings = build_initial_findings(funds=funds)

    assert findings[0].title == "历史基金 DPI 偏低"
    assert findings[0].risk_level == "中"
    assert "低DPI基金" in findings[0].basis


def test_build_report_outline_contains_standard_sections():
    outline = build_report_outline()

    titles = [section.title for section in outline]
    assert titles == [
        "报告摘要",
        "交易背景",
        "目标基金管理人基本情况",
        "目标基金管理人投资情况",
        "拟设立基金情况",
        "财务信息",
        "附录",
    ]
```

- [ ] **Step 2: 运行测试确认失败**

Run: `pytest tests/test_report_builder.py -v`

Expected: FAIL，错误包含 `ModuleNotFoundError`。

- [ ] **Step 3: 写最小实现**

创建 `gpdd_os/report_builder.py`：

```python
from __future__ import annotations

from gpdd_os.calculations import calculate_dpi
from gpdd_os.models import FindingRecord, FundRecord, ReportSection


STANDARD_OUTLINE = [
    "报告摘要",
    "交易背景",
    "目标基金管理人基本情况",
    "目标基金管理人投资情况",
    "拟设立基金情况",
    "财务信息",
    "附录",
]


def build_report_outline() -> list[ReportSection]:
    return [
        ReportSection(section_id=f"S{index}", title=title, bullets=[])
        for index, title in enumerate(STANDARD_OUTLINE, start=1)
    ]


def build_initial_findings(funds: list[FundRecord]) -> list[FindingRecord]:
    findings: list[FindingRecord] = []
    for fund in funds:
        if fund.paid_in_capital is None or fund.distributed_amount is None:
            continue
        dpi = calculate_dpi(fund.paid_in_capital, fund.distributed_amount)
        if dpi is not None and dpi < 0.5:
            findings.append(
                FindingRecord(
                    title="历史基金 DPI 偏低",
                    risk_level="中",
                    basis=f"{fund.fund_name} DPI 为 {dpi:.2f}，低于 0.50 的初步关注阈值。",
                    recommendation="建议进一步关注历史基金退出进度、未退出项目估值质量及后续退出计划。",
                    related_section="目标基金管理人投资情况",
                )
            )
    return findings
```

- [ ] **Step 4: 运行测试确认通过**

Run: `pytest tests/test_report_builder.py -v`

Expected: PASS。

- [ ] **Step 5: 提交**

```bash
git add gpdd_os/report_builder.py tests/test_report_builder.py
git commit -m "feat: 增加初版发现和报告骨架"
```

---

## Task 9: CLI 串联 scan/extract/build-report

**Files:**
- Modify: `gpdd_os/cli.py`
- Create: `tests/test_cli.py`

- [ ] **Step 1: 编写失败测试**

创建 `tests/test_cli.py`：

```python
import json

from gpdd_os.cli import main


def test_scan_command_writes_inventory(tmp_path):
    data_room = tmp_path / "资料包"
    data_room.mkdir()
    (data_room / "尽调项目初步资料需求清单-0201.xlsx").write_bytes(b"sample workbook bytes")
    output = tmp_path / "outputs"

    code = main(["scan", str(data_room), "--output", str(output)])

    assert code == 0
    inventory = json.loads((output / "file_inventory.json").read_text(encoding="utf-8"))
    assert inventory[0]["file_bucket"] == "PPC与资料需求清单"


def test_build_report_command_writes_outline(tmp_path):
    output = tmp_path / "outputs"

    code = main(["build-report", "--output", str(output)])

    assert code == 0
    report = (output / "report_outline.md").read_text(encoding="utf-8")
    assert "# GP 尽调报告骨架" in report
    assert "## 报告摘要" in report
```

- [ ] **Step 2: 运行测试确认失败**

Run: `pytest tests/test_cli.py -v`

Expected: FAIL，因为 CLI 尚不支持参数。

- [ ] **Step 3: 写最小实现**

替换 `gpdd_os/cli.py`：

```python
from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from dataclasses import asdict
from pathlib import Path

from gpdd_os.file_layer import scan_data_room
from gpdd_os.report_builder import build_report_outline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="GPDD Phase 1 prototype")
    subparsers = parser.add_subparsers(dest="command")

    scan_parser = subparsers.add_parser("scan", help="盘点资料包并输出文件清单")
    scan_parser.add_argument("data_room", type=Path)
    scan_parser.add_argument("--output", type=Path, required=True)

    extract_parser = subparsers.add_parser("extract", help="抽取 Excel/PPT 结构化信息")
    extract_parser.add_argument("data_room", type=Path)
    extract_parser.add_argument("--output", type=Path, required=True)

    report_parser = subparsers.add_parser("build-report", help="生成报告骨架")
    report_parser.add_argument("--output", type=Path, required=True)

    return parser


def _write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _run_scan(data_room: Path, output: Path) -> int:
    records = scan_data_room(data_room)
    _write_json(output / "file_inventory.json", [asdict(record) for record in records])
    return 0


def _run_build_report(output: Path) -> int:
    output.mkdir(parents=True, exist_ok=True)
    sections = build_report_outline()
    lines = ["# GP 尽调报告骨架", ""]
    for section in sections:
        lines.extend([f"## {section.title}", "", "- 待填充系统抽取事实、复算结果和人工确认发现。", ""])
    (output / "report_outline.md").write_text("\n".join(lines), encoding="utf-8")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "scan":
        return _run_scan(args.data_room, args.output)
    if args.command == "extract":
        args.output.mkdir(parents=True, exist_ok=True)
        _write_json(args.output / "extract_status.json", {"状态": "第一期暂未实现完整抽取，请先运行 scan 与 build-report。"})
        return 0
    if args.command == "build-report":
        return _run_build_report(args.output)
    parser.print_help()
    return 0
```

- [ ] **Step 4: 运行测试确认通过**

Run: `pytest tests/test_cli.py -v`

Expected: PASS。

- [ ] **Step 5: 提交**

```bash
git add gpdd_os/cli.py tests/test_cli.py
git commit -m "feat: 串联 Phase 1 CLI 输出"
```

---

## Task 10: 在真实资料包上做验收

**Files:**
- Modify: `docs/superpowers/plans/2026-06-06-gpdd-operating-system-phase-1.md`

- [ ] **Step 1: 运行全量测试**

Run: `pytest -v`

Expected: 所有测试 PASS。

- [ ] **Step 2: 运行资料包盘点**

Run:

```bash
python -m gpdd_os.cli scan "/Users/jinkunxiao/Documents/GPDD/财务尽调2.6" --output outputs/gpdd_phase1
```

Expected:

- 生成 `outputs/gpdd_phase1/file_inventory.json`
- JSON 中包含 `财务资料`、`制度与治理文件`、`基金法律文件`、`基金运营资料`、`项目交易证据` 等分类。

- [ ] **Step 3: 生成报告骨架**

Run:

```bash
python -m gpdd_os.cli build-report --output outputs/gpdd_phase1
```

Expected:

- 生成 `outputs/gpdd_phase1/report_outline.md`
- 文件包含 `报告摘要`、`交易背景`、`目标基金管理人基本情况`、`目标基金管理人投资情况`、`拟设立基金情况`、`财务信息`、`附录`。

- [ ] **Step 4: 记录验收结果**

在本计划文件末尾追加：

```markdown
## Phase 1 验收记录

- 测试命令：`pytest -v`
- 资料包盘点命令：`python -m gpdd_os.cli scan "/Users/jinkunxiao/Documents/GPDD/财务尽调2.6" --output outputs/gpdd_phase1`
- 报告骨架命令：`python -m gpdd_os.cli build-report --output outputs/gpdd_phase1`
- 输出文件：
  - `outputs/gpdd_phase1/file_inventory.json`
  - `outputs/gpdd_phase1/report_outline.md`
```

- [ ] **Step 5: 提交**

```bash
git add docs/superpowers/plans/2026-06-06-gpdd-operating-system-phase-1.md outputs/gpdd_phase1/file_inventory.json outputs/gpdd_phase1/report_outline.md
git commit -m "test: 验收 GPDD Phase 1 原型"
```

---

## 自查

### Spec 覆盖

- 文件层：Task 2 和 Task 3 覆盖资料室盘点、分类和 PPC 匹配。
- 数据层：Task 2 定义核心 dataclass，Task 5 抽取基金和项目数据。
- 计算层：Task 7 覆盖基础 MOC、DPI、TVPI、XIRR。
- 报告层：Task 6 和 Task 8 覆盖 PPT 骨架识别、报告标准章节和初版发现。
- 流程串联：Task 9 和 Task 10 覆盖 CLI 编排和真实资料包验收。

### 第一期未覆盖但有意延后

- PDF/Word 制度和 LPA 条款抽取：第二期。
- 管理费完整复算、资本账户完整复算、财务报表变动分析：第二期。
- 估值可比公司候选、OA 截图流程测试、访谈冲突检测、PPT/Word 正式导出：第三期。

### 类型一致性

- `FileRecord`、`FundRecord`、`ProjectRecord`、`FindingRecord`、`ReportSection` 在 Task 2 定义，后续任务均复用相同字段。
- CLI 输出 JSON 使用 `dataclasses.asdict`，字段名与 dataclass 保持一致。
- 计算函数均返回 `float | None` 或抛出明确异常，报告生成只使用已定义字段。

## Phase 1 验收记录

- 测试命令：`pytest -v`
  - 结果：未运行成功，当前环境缺少 `pytest`，输出 `zsh:1: command not found: pytest`。
- 直接 CLI 测试：
  - 命令：直接调用 `tests/test_cli.py` 中的三个测试函数。
  - 结果：通过，输出 `direct cli tests passed`。
- 资料包盘点命令：`python3 -m gpdd_os.cli scan "/Users/jinkunxiao/Documents/GPDD/财务尽调2.6" --output outputs/gpdd_phase1`
  - 结果：通过。
  - 输出：`outputs/gpdd_phase1/file_inventory.json`
  - 文件数量：151。
  - 分类分布：财务资料 46、基金运营资料 33、管理人基础资料 27、制度与治理文件 26、基金法律文件 10、项目交易证据 6、其他资料 2、PPC与资料需求清单 1。
- 报告骨架命令：`python3 -m gpdd_os.cli build-report --output outputs/gpdd_phase1`
  - 结果：通过。
  - 输出：`outputs/gpdd_phase1/report_outline.md`
  - 骨架章节：报告摘要、交易背景、目标基金管理人基本情况、目标基金管理人投资情况、拟设立基金情况、财务信息、附录。
- 集成修复：
  - 验收时发现 `python3 -m gpdd_os.cli ...` 未产生输出，因为 `gpdd_os/cli.py` 缺少模块入口。
  - 已补充 `if __name__ == "__main__": raise SystemExit(main())`，并新增模块执行测试，防止回归。

## Phase 1 集成修复验收记录

- 修复范围：
  - `scan` 保留 `file_inventory.json`，并新增 `ppc_match.json`，在可解析 PPC 清单时输出匹配/缺口结果。
  - `extract` 调用现有 Excel/PPT/基金项目抽取器，输出 `workbook_summaries.json`、`fund_project_records.json`、`ppt_sections.json` 和 `unsupported_legacy_excels.json`。
  - `build-report` 读取 `fund_project_records.json`，调用 `build_initial_findings()`，在报告摘要写入“初版系统发现”。
- 测试命令：
  - 直接调用除 `capsys` fixture 外的测试函数：通过。
  - 单独调用 `main(["--help"])`：返回 0。
- 真实资料包验收命令：
  - `python3 -m gpdd_os.cli scan "/Users/jinkunxiao/Documents/GPDD/财务尽调2.6" --output outputs/gpdd_phase1`：通过。
  - `python3 -m gpdd_os.cli extract "/Users/jinkunxiao/Documents/GPDD/财务尽调2.6" --output outputs/gpdd_phase1`：通过。
  - `python3 -m gpdd_os.cli build-report --output outputs/gpdd_phase1`：通过。
- 输出确认：
  - `outputs/gpdd_phase1/file_inventory.json`
  - `outputs/gpdd_phase1/ppc_match.json`
  - `outputs/gpdd_phase1/workbook_summaries.json`
  - `outputs/gpdd_phase1/fund_project_records.json`
  - `outputs/gpdd_phase1/ppt_sections.json`
  - `outputs/gpdd_phase1/unsupported_legacy_excels.json`
  - `outputs/gpdd_phase1/report_outline.md`
- 抽取统计：
  - 基金记录：18。
  - 项目记录：65。
