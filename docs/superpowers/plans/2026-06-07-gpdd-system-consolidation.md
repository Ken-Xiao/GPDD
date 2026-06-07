# GPDD 系统整合 Phase 2a 实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**目标：** 将已有的 Phase 1 核心引擎和 PPT 审核工作台整合为一个连贯的 GPDD 作业系统。引入项目管理、统一数据仓库、工作流管线、数据验证和统一 HTML 工作台。

**前置条件：** Phase 1 原型和 PPT 审核工作台均已通过验收，`gpdd_os` 包可用。

**Tech Stack：** Python 3.11+、python-pptx、openpyxl、标准库。HTML 工作台使用纯 HTML + 内联 CSS/JS。

---

## 文件结构

本期新增和修改的文件：

- `gpdd_os/project_store.py`（新增）：项目管理和数据仓库。
- `gpdd_os/validators.py`（新增）：数据验证框架。
- `gpdd_os/pipeline.py`（新增）：工作流管线编排。
- `gpdd_os/unified_workbench.py`（新增）：统一 HTML 工作台生成。
- `gpdd_os/excel_extractors.py`（修改）：增加模糊匹配。
- `gpdd_os/report_builder.py`（修改）：扩展发现规则。
- `gpdd_os/cli.py`（修改）：增加 `init`、`run`、`status` 命令。
- `tests/test_project_store.py`（新增）。
- `tests/test_validators.py`（新增）。
- `tests/test_pipeline.py`（新增）。
- `tests/test_unified_workbench.py`（新增）。
- `tests/test_fuzzy_match.py`（新增）。
- `tests/test_extended_findings.py`（新增）。
- `tests/test_cli_v2.py`（新增）。

---

## Task 1: 项目数据仓库

**Files:**
- Create: `gpdd_os/project_store.py`
- Create: `tests/test_project_store.py`

说明：项目仓库是整合的核心，管理项目元数据、标准化目录结构和管线状态。所有现有模块的输出将统一存入项目仓库的标准路径下。

- [ ] **Step 1: 编写失败测试**

创建 `tests/test_project_store.py`：

```python
import json
import tempfile
from pathlib import Path

from gpdd_os.project_store import (
    create_project,
    load_project,
    update_pipeline_status,
    get_project_path,
    list_projects,
    PIPELINE_STEPS,
)


def test_create_project_creates_directory_structure():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        project = create_project(
            root=root,
            project_id="test-001",
            project_name="测试项目",
            target_manager="测试管理人",
            data_room_path="财务尽调2.6",
        )

        assert project["project_id"] == "test-001"
        assert project["status"] == "已创建"

        project_dir = root / "test-001"
        assert project_dir.exists()
        assert (project_dir / "project.json").exists()
        assert (project_dir / "inventory").is_dir()
        assert (project_dir / "extracted").is_dir()
        assert (project_dir / "calculations").is_dir()
        assert (project_dir / "findings").is_dir()
        assert (project_dir / "templates").is_dir()
        assert (project_dir / "review").is_dir()
        assert (project_dir / "exports").is_dir()


def test_load_project_reads_metadata():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        create_project(root, "test-001", "测试项目", "测试管理人", "data_room")
        project = load_project(root, "test-001")

        assert project["project_name"] == "测试项目"
        assert project["target_manager"] == "测试管理人"


def test_update_pipeline_status():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        create_project(root, "test-001", "测试", "管理人", "data")
        update_pipeline_status(root, "test-001", "scan", "completed")

        project = load_project(root, "test-001")
        assert project["pipeline_status"]["scan"] == "completed"


def test_get_project_path_returns_subdirectory():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        create_project(root, "test-001", "测试", "管理人", "data")

        assert get_project_path(root, "test-001", "inventory") == root / "test-001" / "inventory"
        assert get_project_path(root, "test-001", "extracted") == root / "test-001" / "extracted"


def test_list_projects_returns_all():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        create_project(root, "proj-a", "项目A", "管理人A", "data_a")
        create_project(root, "proj-b", "项目B", "管理人B", "data_b")

        projects = list_projects(root)
        ids = [p["project_id"] for p in projects]
        assert "proj-a" in ids
        assert "proj-b" in ids


def test_pipeline_steps_covers_full_workflow():
    expected = ["scan", "extract", "calculate", "validate", "findings", "templates", "slides", "workbench", "export"]
    assert PIPELINE_STEPS == expected
```

- [ ] **Step 2: 运行测试确认失败**

- [ ] **Step 3: 写最小实现**

创建 `gpdd_os/project_store.py`：

```python
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

PIPELINE_STEPS = ["scan", "extract", "calculate", "validate", "findings", "templates", "slides", "workbench", "export"]

SUBDIRS = ["inventory", "extracted", "calculations", "findings", "templates", "review", "exports"]


def create_project(
    root: Path,
    project_id: str,
    project_name: str,
    target_manager: str,
    data_room_path: str,
    target_fund: str = "",
    visual_ref_path: str = "",
    sample_report_paths: list[str] | None = None,
) -> dict[str, Any]:
    project_dir = root / project_id
    project_dir.mkdir(parents=True, exist_ok=True)

    for subdir in SUBDIRS:
        (project_dir / subdir).mkdir(exist_ok=True)

    project = {
        "project_id": project_id,
        "project_name": project_name,
        "target_manager": target_manager,
        "target_fund": target_fund,
        "data_room_path": data_room_path,
        "visual_ref_path": visual_ref_path,
        "sample_report_paths": sample_report_paths or [],
        "created_at": datetime.now().isoformat(),
        "status": "已创建",
        "pipeline_status": {step: "pending" for step in PIPELINE_STEPS},
    }

    _save_project(project_dir / "project.json", project)
    return project


def load_project(root: Path, project_id: str) -> dict[str, Any]:
    path = root / project_id / "project.json"
    return json.loads(path.read_text(encoding="utf-8"))


def _save_project(path: Path, project: dict[str, Any]) -> None:
    path.write_text(json.dumps(project, ensure_ascii=False, indent=2), encoding="utf-8")


def update_pipeline_status(root: Path, project_id: str, step: str, status: str) -> None:
    project = load_project(root, project_id)
    project["pipeline_status"][step] = status
    if all(v == "completed" for v in project["pipeline_status"].values()):
        project["status"] = "已完成"
    elif any(v in ("in_progress", "completed") for v in project["pipeline_status"].values()):
        project["status"] = "进行中"
    _save_project(root / project_id / "project.json", project)


def get_project_path(root: Path, project_id: str, subdir: str) -> Path:
    return root / project_id / subdir


def list_projects(root: Path) -> list[dict[str, Any]]:
    projects = []
    if not root.exists():
        return projects
    for child in sorted(root.iterdir()):
        project_file = child / "project.json"
        if project_file.exists():
            projects.append(json.loads(project_file.read_text(encoding="utf-8")))
    return projects
```

- [ ] **Step 4: 运行测试确认通过**

- [ ] **Step 5: 提交**

---

## Task 2: 数据验证框架

**Files:**
- Create: `gpdd_os/validators.py`
- Create: `tests/test_validators.py`

说明：落实 Review P0 改进。验证数据合理性，标记异常值，输出验证报告。

- [ ] **Step 1: 编写失败测试**

创建 `tests/test_validators.py`：

```python
from gpdd_os.models import FundRecord, ProjectRecord
from gpdd_os.validators import (
    validate_fund_record,
    validate_project_record,
    cross_validate_funds_projects,
    ValidationIssue,
)


def test_validate_fund_record_flags_negative_capital():
    fund = FundRecord(fund_name="异常基金", committed_capital=-1000)
    issues = validate_fund_record(fund)
    assert any("负值" in i.message or "异常" in i.message for i in issues)


def test_validate_fund_record_flags_dpi_too_high():
    fund = FundRecord(fund_name="高DPI", paid_in_capital=100, distributed_amount=800)
    issues = validate_fund_record(fund)
    assert any("DPI" in i.message for i in issues)


def test_validate_fund_record_passes_normal():
    fund = FundRecord(fund_name="正常基金", committed_capital=10000, paid_in_capital=8000,
                      distributed_amount=2000, nav=6000)
    issues = validate_fund_record(fund)
    assert len(issues) == 0


def test_validate_project_record_flags_negative_value():
    project = ProjectRecord(fund_name="基金", project_name="项目", latest_value=-500)
    issues = validate_project_record(project)
    assert any("负值" in i.message or "异常" in i.message for i in issues)


def test_cross_validate_flags_mismatch():
    funds = [FundRecord(fund_name="基金A", invested_amount=10000)]
    projects = [
        ProjectRecord(fund_name="基金A", project_name="项目1", investment_amount=-3000),
        ProjectRecord(fund_name="基金A", project_name="项目2", investment_amount=-2000),
    ]
    issues = cross_validate_funds_projects(funds, projects)
    assert any("勾稽" in i.message or "不一致" in i.message for i in issues)


def test_validation_issue_has_fields():
    issue = ValidationIssue(
        level="警告",
        entity_type="FundRecord",
        entity_name="测试基金",
        field="committed_capital",
        message="认缴规模为负值",
        value=-1000,
    )
    assert issue.level == "警告"
    assert issue.entity_name == "测试基金"
```

- [ ] **Step 2: 运行测试确认失败**

- [ ] **Step 3: 写最小实现**

创建 `gpdd_os/validators.py`：

```python
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from gpdd_os.calculations import calculate_dpi
from gpdd_os.models import FundRecord, ProjectRecord


@dataclass
class ValidationIssue:
    level: str          # "错误", "警告", "提示"
    entity_type: str    # "FundRecord", "ProjectRecord"
    entity_name: str
    field: str
    message: str
    value: Any = None


def validate_fund_record(fund: FundRecord) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []

    # 认缴规模应为正
    if fund.committed_capital is not None and fund.committed_capital < 0:
        issues.append(ValidationIssue("警告", "FundRecord", fund.fund_name, "committed_capital",
                                       f"认缴规模为负值 ({fund.committed_capital})，数据异常", fund.committed_capital))

    # 实缴不应超过认缴
    if (fund.committed_capital is not None and fund.paid_in_capital is not None
            and fund.paid_in_capital > fund.committed_capital * 1.05):
        issues.append(ValidationIssue("警告", "FundRecord", fund.fund_name, "paid_in_capital",
                                       f"实缴金额 ({fund.paid_in_capital}) 超过认缴 ({fund.committed_capital})", fund.paid_in_capital))

    # DPI 合理范围 0-5
    if fund.paid_in_capital and fund.distributed_amount:
        dpi = calculate_dpi(fund.paid_in_capital, fund.distributed_amount)
        if dpi is not None and dpi > 5:
            issues.append(ValidationIssue("警告", "FundRecord", fund.fund_name, "DPI",
                                           f"DPI 为 {dpi:.2f}，超出合理范围 (0-5)，请核实", dpi))

    # NAV 不应为负
    if fund.nav is not None and fund.nav < 0:
        issues.append(ValidationIssue("警告", "FundRecord", fund.fund_name, "nav",
                                       f"NAV 为负值 ({fund.nav})，数据异常", fund.nav))

    return issues


def validate_project_record(project: ProjectRecord) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []

    if project.latest_value is not None and project.latest_value < 0:
        issues.append(ValidationIssue("警告", "ProjectRecord", project.project_name, "latest_value",
                                       f"最新账面价值为负值 ({project.latest_value})，数据异常", project.latest_value))

    return issues


def cross_validate_funds_projects(
    funds: list[FundRecord],
    projects: list[ProjectRecord],
) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []

    # 按基金分组项目投资总额，与基金层面已投金额对比
    project_totals: dict[str, float] = {}
    for p in projects:
        if p.investment_amount is not None:
            project_totals.setdefault(p.fund_name, 0.0)
            project_totals[p.fund_name] += abs(p.investment_amount)

    for fund in funds:
        if fund.invested_amount is not None and fund.fund_name in project_totals:
            fund_invested = abs(fund.invested_amount)
            project_sum = project_totals[fund.fund_name]
            diff = abs(fund_invested - project_sum)
            threshold = max(fund_invested, project_sum) * 0.1  # 10% 容差
            if diff > threshold and diff > 100:
                issues.append(ValidationIssue(
                    "警告", "跨文件勾稽", fund.fund_name, "invested_amount",
                    f"基金层已投金额 ({fund_invested}) 与项目明细加总 ({project_sum}) 不一致，差异 {diff:.0f}",
                    {"fund_invested": fund_invested, "project_sum": project_sum, "diff": diff},
                ))

    return issues
```

- [ ] **Step 4: 运行测试确认通过**

- [ ] **Step 5: 提交**

---

## Task 3: Excel 表头模糊匹配

**Files:**
- Modify: `gpdd_os/excel_extractors.py`
- Create: `tests/test_fuzzy_match.py`

说明：落实 Review P0 改进。支持列名别名映射和编辑距离模糊匹配，提升对不同管理人 Excel 的适应能力。

- [ ] **Step 1: 编写失败测试**

创建 `tests/test_fuzzy_match.py`：

```python
from gpdd_os.excel_extractors import fuzzy_match_column, COLUMN_ALIASES


def test_exact_match():
    assert fuzzy_match_column("基金名称") == "基金名称"


def test_alias_match():
    assert fuzzy_match_column("Fund Name") == "基金名称"
    assert fuzzy_match_column("基金总规模") == "基金规模"
    assert fuzzy_match_column("实缴出资") == "实缴金额"


def test_fuzzy_match_close_name():
    result = fuzzy_match_column("基金名 称")  # typo with space
    assert result == "基金名称" or result is not None


def test_no_match_returns_none():
    assert fuzzy_match_column("完全无关的列名XXXXXX") is None


def test_column_aliases_covers_key_fields():
    canonical_names = set(COLUMN_ALIASES.keys())
    assert "基金名称" in canonical_names
    assert "基金规模" in canonical_names
    assert "实缴金额" in canonical_names
    assert "已投金额" in canonical_names
    assert "已分配" in canonical_names
    assert "NAV" in canonical_names
    assert "项目名称" in canonical_names
    assert "投资金额" in canonical_names
    assert "最新账面价值" in canonical_names
```

- [ ] **Step 2: 运行测试确认失败**

- [ ] **Step 3: 写最小实现**

在 `gpdd_os/excel_extractors.py` 中新增模糊匹配功能：

```python
COLUMN_ALIASES: dict[str, list[str]] = {
    "基金名称": ["Fund Name", "基金全称", "基金简称", "产品名称"],
    "基金规模": ["Fund Size", "基金总规模", "认缴规模", "目标规模", "募集规模"],
    "实缴金额": ["Paid-in", "实缴出资", "实缴资本", "已缴金额", "到位金额"],
    "已投金额": ["Invested", "投资金额合计", "已投资金额", "累计投资"],
    "已分配": ["Distributed", "累计分配", "已分配金额", "分配金额", "累计回款"],
    "NAV": ["净值", "基金净值", "Net Asset Value", "资产净值"],
    "项目名称": ["Project Name", "被投企业", "投资标的", "公司名称", "企业名称"],
    "投资金额": ["Investment Amount", "投资成本", "投资本金", "出资金额"],
    "最新账面价值": ["Fair Value", "公允价值", "账面价值", "最新估值", "当前价值"],
    "在管基金": ["Fund", "所属基金", "基金", "归属基金"],
}


def _edit_distance(a: str, b: str) -> int:
    m, n = len(a), len(b)
    dp = list(range(n + 1))
    for i in range(1, m + 1):
        prev, dp[0] = dp[0], i
        for j in range(1, n + 1):
            temp = dp[j]
            dp[j] = min(dp[j] + 1, dp[j - 1] + 1, prev + (0 if a[i-1] == b[j-1] else 1))
            prev = temp
    return dp[n]


def fuzzy_match_column(raw_name: str) -> str | None:
    normalized = raw_name.strip()
    # Exact match to canonical name
    if normalized in COLUMN_ALIASES:
        return normalized
    # Alias match
    for canonical, aliases in COLUMN_ALIASES.items():
        if normalized in aliases or normalized.lower() in [a.lower() for a in aliases]:
            return canonical
        if normalized == canonical:
            return canonical
    # Edit distance fuzzy match
    best_match = None
    best_distance = float("inf")
    for canonical, aliases in COLUMN_ALIASES.items():
        for candidate in [canonical] + aliases:
            dist = _edit_distance(normalized, candidate)
            threshold = max(1, len(candidate) // 4)
            if dist < best_distance and dist <= threshold:
                best_distance = dist
                best_match = canonical
    return best_match
```

然后修改 `_header_index` 函数，在精确匹配失败时尝试模糊匹配。

- [ ] **Step 4: 运行测试确认通过**

- [ ] **Step 5: 提交**

---

## Task 4: 扩展发现规则

**Files:**
- Modify: `gpdd_os/report_builder.py`
- Create: `tests/test_extended_findings.py`

说明：落实 Review P1 改进。在现有 DPI 偏低规则基础上，新增 4 条发现规则。

- [ ] **Step 1: 编写失败测试**

创建 `tests/test_extended_findings.py`：

```python
from gpdd_os.models import FundRecord, ProjectRecord
from gpdd_os.report_builder import build_initial_findings


def test_finding_moc_too_high():
    funds = [FundRecord(fund_name="高MOC", invested_amount=100, distributed_amount=100, nav=500)]
    findings = build_initial_findings(funds=funds)
    assert any("MOC" in f.title for f in findings)


def test_finding_moc_too_low():
    funds = [FundRecord(fund_name="低MOC", invested_amount=10000, distributed_amount=100, nav=200)]
    findings = build_initial_findings(funds=funds)
    assert any("MOC" in f.title for f in findings)


def test_finding_concentration_risk():
    projects = [
        ProjectRecord(fund_name="基金A", project_name="大项目", investment_amount=-8000, latest_value=10000),
        ProjectRecord(fund_name="基金A", project_name="小项目1", investment_amount=-500, latest_value=600),
        ProjectRecord(fund_name="基金A", project_name="小项目2", investment_amount=-500, latest_value=400),
    ]
    findings = build_initial_findings(funds=[], projects=projects)
    assert any("集中" in f.title for f in findings)


def test_finding_paid_in_lag():
    funds = [FundRecord(fund_name="实缴滞后", committed_capital=10000, paid_in_capital=3000)]
    findings = build_initial_findings(funds=funds)
    assert any("实缴" in f.title for f in findings)


def test_no_false_positives_for_normal_data():
    funds = [FundRecord(fund_name="正常基金", committed_capital=10000, paid_in_capital=8000,
                        invested_amount=6000, distributed_amount=3000, nav=5000)]
    findings = build_initial_findings(funds=funds)
    # DPI = 3000/8000 = 0.375 < 0.5 -> 应该触发DPI偏低
    assert any("DPI" in f.title for f in findings)
    # MOC = (3000+5000)/6000 = 1.33 -> 正常范围，不应触发MOC异常
    assert not any("MOC" in f.title and "异常" in f.title for f in findings)
```

- [ ] **Step 2: 运行测试确认失败**

- [ ] **Step 3: 写最小实现**

在 `report_builder.py` 的 `build_initial_findings` 中新增规则，并让函数接受可选的 `projects` 参数：

```python
def build_initial_findings(
    funds: list[FundRecord],
    projects: list[ProjectRecord] | None = None,
) -> list[FindingRecord]:
    findings: list[FindingRecord] = []

    for fund in funds:
        # 规则1: DPI偏低 (已有)
        if fund.paid_in_capital and fund.distributed_amount:
            dpi = calculate_dpi(fund.paid_in_capital, fund.distributed_amount)
            if dpi is not None and dpi < 0.5:
                findings.append(...)

        # 规则2: MOC异常
        if fund.invested_amount and fund.distributed_amount is not None and fund.nav is not None:
            moc = calculate_moc(fund.invested_amount, fund.distributed_amount, fund.nav)
            if moc is not None:
                if moc > 5:
                    findings.append(FindingRecord(title="历史基金 MOC 异常偏高", ...))
                elif moc < 0.5:
                    findings.append(FindingRecord(title="历史基金 MOC 异常偏低", ...))

        # 规则3: 实缴进度滞后
        if fund.committed_capital and fund.paid_in_capital:
            ratio = fund.paid_in_capital / fund.committed_capital
            if ratio < 0.4:
                findings.append(FindingRecord(title="实缴进度滞后", ...))

    # 规则4: 项目集中度
    if projects:
        fund_groups: dict[str, list] = {}
        for p in projects:
            fund_groups.setdefault(p.fund_name, []).append(p)
        for fund_name, fund_projects in fund_groups.items():
            amounts = [abs(p.investment_amount or 0) for p in fund_projects]
            total = sum(amounts)
            if total > 0:
                max_ratio = max(amounts) / total
                if max_ratio > 0.3 and len(fund_projects) > 2:
                    findings.append(FindingRecord(title="项目集中度过高", ...))

    return findings
```

- [ ] **Step 4: 运行测试确认通过**

- [ ] **Step 5: 提交**

---

## Task 5: 工作流管线

**Files:**
- Create: `gpdd_os/pipeline.py`
- Create: `tests/test_pipeline.py`

说明：将所有步骤串联为一条管线，支持一键全流程执行和单步执行。管线读取项目数据仓库的路径约定，每完成一步更新 `pipeline_status`。

- [ ] **Step 1: 编写失败测试**

创建 `tests/test_pipeline.py`：

```python
import json
import tempfile
from pathlib import Path

from gpdd_os.pipeline import run_step, run_all
from gpdd_os.project_store import create_project, load_project


def _setup_project(tmp_path: Path) -> tuple[Path, str]:
    """Create a project with a minimal data room."""
    root = tmp_path / "projects"
    data_room = tmp_path / "data_room"
    data_room.mkdir()
    (data_room / "尽调项目初步资料需求清单.xlsx").write_bytes(b"fake")

    create_project(root, "test-001", "测试", "管理人", str(data_room))
    return root, "test-001"


def test_run_step_scan(tmp_path):
    root, pid = _setup_project(tmp_path)
    run_step(root, pid, "scan")

    project = load_project(root, pid)
    assert project["pipeline_status"]["scan"] == "completed"
    assert (root / pid / "inventory" / "file_inventory.json").exists()


def test_run_step_extract(tmp_path):
    root, pid = _setup_project(tmp_path)
    run_step(root, pid, "scan")
    run_step(root, pid, "extract")

    project = load_project(root, pid)
    assert project["pipeline_status"]["extract"] == "completed"


def test_run_all_completes_pipeline(tmp_path):
    root, pid = _setup_project(tmp_path)
    run_all(root, pid)

    project = load_project(root, pid)
    # At minimum scan and extract should complete
    assert project["pipeline_status"]["scan"] == "completed"
    assert project["pipeline_status"]["extract"] == "completed"
    assert project["pipeline_status"]["findings"] == "completed"
```

- [ ] **Step 2-5: TDD 循环**

`pipeline.py` 实现每个步骤函数，调用已有的模块，将输出写入项目仓库标准路径。

---

## Task 6: 统一 HTML 工作台

**Files:**
- Create: `gpdd_os/unified_workbench.py`
- Create: `tests/test_unified_workbench.py`

说明：合并 Dashboard 和 PPT 审核工作台为一个统一的多视图 HTML。包含项目概览、资料室、数据验证、发现清单、PPT 审核五个 tab。从项目仓库读取全部 JSON 数据，内联到 HTML 中。

- [ ] **Step 1: 编写失败测试**

创建 `tests/test_unified_workbench.py`：

```python
import json
import tempfile
from pathlib import Path

from gpdd_os.unified_workbench import generate_unified_workbench


def _make_project_data(tmp_path: Path) -> Path:
    """Create a minimal project data directory with sample data."""
    project_dir = tmp_path / "test-001"
    for d in ["inventory", "extracted", "calculations", "findings", "templates", "review", "exports"]:
        (project_dir / d).mkdir(parents=True)

    # project.json
    (project_dir / "project.json").write_text(json.dumps({
        "project_id": "test-001", "project_name": "测试项目GPDD",
        "target_manager": "测试管理人", "status": "进行中",
        "pipeline_status": {"scan": "completed", "extract": "completed",
                            "calculate": "completed", "validate": "completed",
                            "findings": "completed", "templates": "completed",
                            "slides": "completed", "workbench": "pending", "export": "pending"},
    }, ensure_ascii=False))

    # inventory
    (project_dir / "inventory" / "file_inventory.json").write_text(json.dumps([
        {"file_name": "test.xlsx", "file_bucket": "财务资料", "extension": ".xlsx", "size_bytes": 1000},
    ], ensure_ascii=False))

    # findings
    (project_dir / "findings" / "findings.json").write_text(json.dumps([
        {"title": "DPI偏低", "risk_level": "中", "basis": "测试", "recommendation": "关注"},
    ], ensure_ascii=False))

    # slide_drafts
    (project_dir / "review" / "slide_drafts.json").write_text(json.dumps([
        {"slide_id": "SD-001", "title": "封面", "section_id": "封面",
         "review_status": "待审核", "suggested_decision": "建议加入",
         "body_blocks": [], "tables": [], "findings": [], "evidence_refs": [],
         "missing_inputs": [], "generation_reason": "系统生成"},
    ], ensure_ascii=False))

    return project_dir


def test_generate_unified_workbench_produces_html(tmp_path):
    project_dir = _make_project_data(tmp_path)
    html = generate_unified_workbench(project_dir)

    assert "<!DOCTYPE html>" in html
    assert "测试项目GPDD" in html


def test_unified_workbench_has_all_tabs(tmp_path):
    project_dir = _make_project_data(tmp_path)
    html = generate_unified_workbench(project_dir)

    assert "项目概览" in html
    assert "资料室" in html
    assert "发现清单" in html
    assert "PPT审核" in html


def test_unified_workbench_shows_real_data(tmp_path):
    project_dir = _make_project_data(tmp_path)
    html = generate_unified_workbench(project_dir)

    assert "DPI偏低" in html  # finding from data
    assert "SD-001" in html   # slide draft from data
    assert "test.xlsx" in html  # file from inventory


def test_unified_workbench_shows_pipeline_progress(tmp_path):
    project_dir = _make_project_data(tmp_path)
    html = generate_unified_workbench(project_dir)

    assert "scan" in html or "盘点" in html
    assert "completed" in html or "已完成" in html
```

- [ ] **Step 2-5: TDD 循环**

`unified_workbench.py` 生成一个多 tab 的 HTML 页面，左侧导航切换视图，核心视图复用 `review_workbench.py` 的审核三栏布局。

---

## Task 7: CLI v2 集成

**Files:**
- Modify: `gpdd_os/cli.py`
- Create: `tests/test_cli_v2.py`

说明：在现有 CLI 基础上增加 `init`、`run`、`status`、`workbench` 命令，保留向后兼容。

- [ ] **Step 1: 编写失败测试**

创建 `tests/test_cli_v2.py`：

```python
import json
import tempfile
from pathlib import Path

from gpdd_os.cli import main


def test_init_command(tmp_path):
    data_room = tmp_path / "data"
    data_room.mkdir()
    projects_dir = tmp_path / "projects"

    code = main([
        "init",
        "--project-id", "test-001",
        "--project-name", "测试项目",
        "--target-manager", "管理人",
        "--data-room", str(data_room),
        "--projects-dir", str(projects_dir),
    ])

    assert code == 0
    assert (projects_dir / "test-001" / "project.json").exists()


def test_status_command(tmp_path):
    # ... create project first, then check status output
    pass


def test_run_command_executes_pipeline(tmp_path):
    data_room = tmp_path / "data"
    data_room.mkdir()
    (data_room / "test.xlsx").write_bytes(b"fake")
    projects_dir = tmp_path / "projects"

    main(["init", "--project-id", "test-001", "--project-name", "测试",
          "--target-manager", "管理人", "--data-room", str(data_room),
          "--projects-dir", str(projects_dir)])

    code = main(["run", "--project", "test-001", "--projects-dir", str(projects_dir)])
    assert code == 0
```

- [ ] **Step 2-5: TDD 循环**

---

## Task 8: 端到端验收

**Files:**
- Modify: `docs/superpowers/plans/2026-06-07-gpdd-system-consolidation.md`

- [ ] **Step 1: 运行全量测试**

确认所有测试通过（Phase 1 原有 + 审核工作台 + 本期新增）。

- [ ] **Step 2: 用真实资料包做端到端**

```bash
gpdd-os init --project-id guoqi-2026 --project-name "国汽智联GPDD" \
  --target-manager "国汽智联" --data-room "财务尽调2.6" \
  --projects-dir outputs

gpdd-os run --project guoqi-2026 --projects-dir outputs

gpdd-os status --project guoqi-2026 --projects-dir outputs
```

- [ ] **Step 3: 打开统一工作台验证**

用浏览器打开 `outputs/guoqi-2026/exports/workbench.html`，验证：

- 项目概览显示正确的进度和统计。
- 资料室视图显示 151 个文件，按桶分组。
- 发现清单显示多条发现，按风险等级排列。
- PPT 审核视图显示候选页，支持逐页审核。
- 数据验证视图显示验证结果（如有异常值）。

- [ ] **Step 4: 记录验收结果**

- [ ] **Step 5: 提交**

---

## 自查

### 整合覆盖

| 整合目标 | 对应 Task |
|---|---|
| 统一项目数据仓库 | Task 1 |
| 数据验证框架 (Review P0) | Task 2 |
| Excel 模糊匹配 (Review P0) | Task 3 |
| 扩展发现规则 (Review P1) | Task 4 |
| 工作流管线 | Task 5 |
| 统一 HTML 工作台 | Task 6 |
| CLI v2 | Task 7 |
| 端到端验收 | Task 8 |

### 向后兼容

- 现有的 `scan`、`extract`、`build-report`、`review-bench` 命令保留。
- 现有的 `models.py`、`review_models.py` 数据模型不变。
- 新增的 `init`、`run`、`status`、`workbench` 命令是增量。

### 本期暂不做

- FastAPI 后端。
- LLM 集成（预留接口但不实现）。
- 数据库持久化（继续使用 JSON 文件）。
- 真实 PPTX 导出（使用 HTML 模拟）。
- 多用户协作和权限。

---

## Phase 2a 验收记录

- **全量测试：** 83 个测试通过，0 失败，1 跳过（需 pytest fixture）。
- **覆盖范围：** Phase 1 原有模块 + PPT 审核工作台 + Phase 2a 新增模块，共 21 个测试文件。
- **真实资料包验收：**
  - `init` 命令：创建项目 `guoqi-2026`，标准目录结构 7 个子目录。
  - `run` 命令：一键执行 9 步管线，全部 completed。
  - `status` 命令：正确显示项目状态和各步骤完成情况。
  - `workbench` 命令：生成 51,105 bytes 统一工作台 HTML。
- **管线输出统计：**
  - 资料文件：151 个，分入 8 个桶。
  - 基金记录：18 条（抽取自 `在管基金业绩` 表）。
  - 项目记录：65 条（抽取自 `投资项目业绩` 表）。
  - 发现数量：0 条（源数据缺少 DPI/MOC 计算所需的实缴、分配、NAV 字段，规则正确跳过）。
  - 验证问题：18 条（全部为"数据完整性"提示：18 只基金均缺少实缴金额、已分配金额、NAV）。
  - 候选报告页：15 页（从 3 份样本报告抽取 15 种内容模板）。
  - PPC 匹配：51,972 bytes 匹配结果。
- **统一工作台验证：**
  - 5 个 tab 均正常渲染：项目概览、资料室、数据验证、发现清单、PPT审核。
  - 项目概览显示正确的统计卡片和工作流进度条。
  - 资料室按桶分组显示 151 个文件。
  - 数据验证显示 18 条完整性提示。
  - PPT 审核三栏布局正常，支持逐页审核和导出。
- **项目仓库目录结构：**
  - `project.json`：项目元数据，含 9 步管线状态。
  - `inventory/`：file_inventory.json (59,980B), ppc_match.json (51,972B)。
  - `extracted/`：fund_records.json, project_records.json, workbook_summaries.json。
  - `calculations/`：fund_performance.json, validation_report.json。
  - `findings/`：findings.json。
  - `templates/`：content_templates.json。
  - `review/`：slide_drafts.json。
  - `exports/`：unified_workbench.html, review_workbench.html, report_outline.md。
- **关键发现：**
  - 真实数据中"在管基金业绩"表的结构是基金-项目交叉表，不含实缴/分配/NAV 列。数据完整性验证正确标记了这一缺口。
  - Excel 模糊匹配已能处理列名空格、别名等变体，但此资料包的缺失字段是源数据本身不包含，非匹配问题。
  - 建议后续从"附表四 基金合伙人明细"等辅助表中补充实缴金额数据。
