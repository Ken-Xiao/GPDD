# GPDD 作业系统整合设计文档

## 现状盘点

### 已建成的组件

系统已经过两轮 superpowers 迭代，形成了以下五个独立组件：

**1. gpdd_os 核心引擎（Phase 1 原型，已验收）**

Python CLI 工具，包含六层：

- 文件层（`file_layer.py`）：资料室盘点、分类、PPC 匹配。151 文件分入 8 个桶，PPC 匹配输出已收/缺失。
- 数据层（`models.py`）：FileRecord、FundRecord、ProjectRecord、FindingRecord、ReportSection 五个核心 dataclass。
- 抽取层（`excel_extractors.py` + `ppt_extractors.py`）：Excel 工作簿摘要、基金/项目业绩抽取，PPT 文本和章节骨架抽取。已从真实资料包抽取 18 条基金、65 条项目。
- 计算层（`calculations.py`）：MOC、DPI、TVPI、XIRR 复算。
- 报告层（`report_builder.py`）：报告骨架、初版发现清单。
- CLI 编排（`cli.py`）：`scan`、`extract`、`build-report` 三个命令。

**2. PPT 审核工作台（刚完成，已验收）**

在核心引擎基础上新增七个模块：

- 审核数据模型（`review_models.py`）：VisualTheme、SlideLayoutTemplate、GPDDContentTemplate、SlideDraft、SlideReview、FinalReportManifest。
- 视觉主题抽取器（`visual_theme_extractor.py`）：从参考 PPT 抽取字体、色板、页面尺寸。
- 布局模板抽取器（`layout_extractor.py`）：分析 shape 推断页型。
- 内容模板抽取器（`content_template_extractor.py`）：匹配 19 种 GPDD 内容页型。
- 候选页生成器（`slide_generator.py`）：根据模板和项目数据生成 SlideDraft。
- 审核持久化（`review_persistence.py`）：保存/加载 SlideDraft、SlideReview、FinalReportManifest。
- HTML 工作台（`review_workbench.py`）：三栏布局审核界面。
- CLI 集成：`review-bench` 命令。

**3. Dashboard HTML（独立存在）**

`gpdd-dashboard.html`：基于 Tailwind 的独立前端仪表盘，包含项目概览、资料室、发现清单等模块的 UI 框架。目前是静态 mock 数据，未与后端连通。

**4. Review 报告（设计审阅记录）**

`GPDD系统计划Review报告.md`：对系统设计和实施计划的第三方审阅，提出了 9 项改进建议，按 P0/P1/P2 分级。

**5. 原始资料**

- `财务尽调2.6/`：国汽智联真实资料包，151 文件。
- 三份已完成报告样本 PPT。
- 一份尽调问卷 Word。
- 视觉参考 PPT（在 Downloads 目录）。

### 现有问题

**组件之间缺少连接：**

1. Dashboard 是纯静态 HTML，不读取 `gpdd_os` 的输出。用户需要在命令行跑 `scan`/`extract`/`build-report`/`review-bench`，再分别打开 JSON 和 HTML 文件查看结果。
2. Phase 1 的 `build-report` 输出的是 Markdown 骨架，PPT 审核工作台输出的是 HTML 审核界面，两者之间没有数据流转——审核通过的页面无法回流到最终 PPT 导出。
3. 文件层、数据层、计算层的输出（JSON 文件）之间通过文件路径硬连接，缺少统一的项目上下文管理。
4. Review 报告提出的核心改进（Excel 鲁棒性、数据验证、LLM 接口）尚未落实。

**用户体验断裂：**

一个完整的尽调项目需要经历：创建项目 → 上传资料 → 盘点分类 → 抽取数据 → 复算业绩 → 生成发现 → 生成候选页 → 审核页面 → 导出报告。目前这些步骤分散在四个 CLI 命令和两个独立 HTML 文件中，没有统一的工作流编排。

## 整合目标

将现有的五个组件整合为一个连贯的 GPDD 作业系统，实现：

1. **统一项目上下文**：一个项目的所有数据（资料盘点、抽取结果、复算数据、发现清单、候选页、审核结果）通过统一的项目 ID 和目录结构关联。
2. **端到端工作流**：从资料上传到报告导出，形成一条自动化管线，每一步的输出是下一步的输入。
3. **统一交互界面**：Dashboard 不再是 mock，而是真正读取系统数据、展示项目状态、承载审核交互的工作台。
4. **落实 Review 改进**：将 Review 报告中的 P0/P1 改进集成到工作流中。

## 整合架构

```
┌─────────────────────────────────────────────────────────────────┐
│                    GPDD 作业系统 v2                              │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌─────────┐  ┌──────────┐  ┌──────────┐  ┌──────────────────┐ │
│  │ 项目管理 │→│ 资料盘点  │→│ 数据抽取  │→│ 复算与发现       │ │
│  │ (新增)   │  │(file_layer)│ │(extractors)│ │(calc+findings)  │ │
│  └─────────┘  └──────────┘  └──────────┘  └──────────────────┘ │
│       │              │              │               │           │
│       ▼              ▼              ▼               ▼           │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │                项目数据仓库 (project store)                │   │
│  │   outputs/{project_id}/                                   │   │
│  │     project.json          ← 项目元数据                    │   │
│  │     inventory/            ← 资料盘点                       │   │
│  │     extracted/            ← 抽取结果                       │   │
│  │     calculations/         ← 复算结果                       │   │
│  │     findings/             ← 发现清单                       │   │
│  │     templates/            ← 视觉+内容+布局模板             │   │
│  │     review/               ← 候选页+审核结果+终稿清单       │   │
│  │     exports/              ← 最终导出物                     │   │
│  └──────────────────────────────────────────────────────────┘   │
│       │                                                         │
│       ▼                                                         │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │              报告层                                        │   │
│  │   模板抽取 → 候选页生成 → 审核工作台 → 终稿清单 → 导出    │   │
│  └──────────────────────────────────────────────────────────┘   │
│       │                                                         │
│       ▼                                                         │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │              统一工作台 HTML                                │   │
│  │   项目看板 + 资料室 + 发现清单 + PPT 审核 + 导出控制台      │   │
│  └──────────────────────────────────────────────────────────┘   │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

## 整合方案细节

### 1. 统一项目数据仓库

新增 `gpdd_os/project_store.py`，管理项目生命周期和数据存储。

每个项目的标准目录结构：

```
outputs/{project_id}/
  project.json                  # 项目元数据
  inventory/
    file_inventory.json         # 文件盘点
    ppc_match.json              # PPC 匹配
  extracted/
    workbook_summaries.json     # Excel 摘要
    fund_records.json           # 基金记录
    project_records.json        # 项目记录
    ppt_sections.json           # PPT 章节
    unsupported_files.json      # 不支持的文件
  calculations/
    fund_performance.json       # 基金业绩复算
    project_performance.json    # 项目业绩复算
    validation_report.json      # 数据验证报告（Review P0）
  findings/
    findings.json               # 发现清单
    open_questions.json         # 开放问题
  templates/
    visual_theme.json           # 视觉主题
    layout_templates.json       # 布局模板
    content_templates.json      # 内容模板
  review/
    slide_drafts.json           # 候选页
    slide_reviews.json          # 审核结果
    final_manifest.json         # 终稿清单
  exports/
    review_workbench.html       # 审核工作台
    report_outline.md           # 报告骨架
```

`project.json` 结构：

```json
{
  "project_id": "guoqi-2026",
  "project_name": "国汽智联GPDD",
  "target_manager": "国汽智联",
  "target_fund": "国汽远思",
  "data_room_path": "财务尽调2.6",
  "visual_ref_path": "slides_20260605014724.pptx",
  "sample_report_paths": ["创新工场...pptx", "国汽智联...pptx", "某集成电路...pptx"],
  "created_at": "2026-06-07T10:00:00",
  "status": "进行中",
  "pipeline_status": {
    "scan": "completed",
    "extract": "completed",
    "calculate": "completed",
    "validate": "pending",
    "generate_findings": "completed",
    "template_extract": "completed",
    "generate_slides": "completed",
    "review": "in_progress",
    "export": "pending"
  }
}
```

### 2. 统一工作流管线

新增 `gpdd_os/pipeline.py`，将现有的 `scan` → `extract` → `build-report` → `review-bench` 串联为一条自动化管线。

管线步骤：

1. `init`：创建项目和 `project.json`。
2. `scan`：资料室盘点和 PPC 匹配。
3. `extract`：Excel/PPT 数据抽取。
4. `calculate`：业绩复算（DPI、TVPI、MOC、XIRR）。
5. `validate`：数据验证（Review P0：数值范围、必填字段、异常值标记）。
6. `findings`：生成发现清单和开放问题。
7. `templates`：抽取视觉+布局+内容模板。
8. `slides`：生成候选报告页。
9. `workbench`：生成 HTML 审核工作台。
10. `export`：根据审核结果导出终稿。

CLI 改进：

```bash
# 一键全流程
gpdd-os run --project guoqi-2026 --data-room 财务尽调2.6

# 单步执行
gpdd-os init --project-name "国汽智联GPDD" --data-room 财务尽调2.6
gpdd-os scan --project guoqi-2026
gpdd-os extract --project guoqi-2026
gpdd-os review-bench --project guoqi-2026

# 查看状态
gpdd-os status --project guoqi-2026
```

### 3. 统一工作台 HTML

将 Dashboard 和 PPT 审核工作台合并为一个统一的 HTML 工作台，包含以下视图：

**项目概览（首页）**
- 项目进度条（管线步骤完成百分比）。
- 资料盘点统计（文件数、分类分布、PPC 完成率）。
- 数据抽取统计（基金数、项目数、解析率）。
- 发现统计（高/中/低风险、开放问题数）。
- 候选报告页统计（总数、待审核、已通过、已驳回）。

**资料室视图**
- 文件列表按桶分组，显示文件名、大小、解析状态。
- PPC 匹配状态（已收到/缺失/部分）。
- 点击文件可展开解析摘要。

**数据验证视图（Review P0 落地）**
- 验证规则列表和执行结果。
- 异常值高亮。
- 跨文件勾稽检查结果。

**发现清单视图**
- 按风险等级分组的发现卡片。
- 每个发现显示事实依据、证据引用、建议。
- 可标记发现状态：待确认、已确认、已驳回、已解决。

**PPT 审核视图（现有审核工作台）**
- 三栏布局，逐页审核候选报告页。
- 从统一项目数据仓库读取 SlideDraft。

**导出控制台**
- 显示最终报告清单（FinalReportManifest）。
- 一键导出按钮。
- 导出历史。

### 4. 落实 Review 改进

**P0：数据验证框架**

新增 `gpdd_os/validators.py`：

- `validate_fund_record(fund) -> list[ValidationIssue]`：检查基金规模为正、DPI 合理范围（0-5）、实缴不超过认缴等。
- `validate_project_record(project) -> list[ValidationIssue]`：检查投资金额符号、账面价值非负等。
- `cross_validate(funds, projects) -> list[ValidationIssue]`：项目投资总额与基金已投金额勾稽。
- 验证结果存入 `calculations/validation_report.json`。

**P0：Excel 表头模糊匹配**

改进 `excel_extractors.py`：

- 新增 `COLUMN_ALIASES` 映射（如 "基金规模" ↔ "Fund Size" ↔ "基金总规模" ↔ "规模"）。
- 使用编辑距离匹配未能精确命中的列名。
- 表头位置自动探测（不假设第 1 行是表头）。

**P1：更多发现规则**

改进 `report_builder.py`，新增规则：

- MOC 异常高（>5x）或异常低（<0.5x）。
- 管理费计算差异（如有管理费数据）。
- 基金到期但 DPI 低。
- 项目集中度过高（单一项目占比 >30%）。
- 实缴进度异常（实缴/认缴 < 50% 但基金已运营超过投资期一半）。

### 5. 从 CLI 工具到可分享工作台的过渡

Phase 2 的最终形态是一个可以在浏览器中使用的工作台。整合路径：

1. **Phase 2a（本次）：** 将所有组件通过统一项目仓库连接，CLI 一键跑完全流程并生成一个自包含的 HTML 工作台，工作台能读取所有 JSON 数据并呈现完整项目视图。
2. **Phase 2b（后续）：** 引入 FastAPI 后端，HTML 工作台从直接读文件改为通过 API 读写数据。
3. **Phase 3：** 引入 LLM 集成、多用户协作、权限管理。

## 下一步实施范围

### Phase 2a 范围（本次实施）

1. 项目数据仓库（`project_store.py`）：项目创建、状态管理、标准化目录结构。
2. 工作流管线（`pipeline.py`）：串联全部步骤，支持 `run` 一键执行和单步执行。
3. 数据验证框架（`validators.py`）：Review P0 改进。
4. Excel 表头模糊匹配：Review P0 改进。
5. 扩展发现规则：Review P1 改进。
6. 统一工作台 HTML：合并 Dashboard 和审核工作台，读取项目仓库数据。
7. CLI 改进：统一命令格式，增加 `init`、`run`、`status` 命令。

### 暂不做

- FastAPI 后端（Phase 2b）。
- LLM 集成（Phase 3）。
- 数据库持久化（Phase 2b）。
- 多用户协作和权限（Phase 3）。
- 真实 PPTX 导出（Phase 3）。

## 验收标准

1. `gpdd-os init` 能创建项目和标准目录结构。
2. `gpdd-os run` 能一键完成资料盘点到工作台生成的全流程。
3. `gpdd-os status` 能显示项目各步骤的完成状态。
4. 数据验证能标记出异常值并写入验证报告。
5. Excel 抽取能模糊匹配常见列名变体。
6. 发现清单至少包含 5 种规则。
7. 统一工作台 HTML 能在单个文件中展示项目概览、资料室、发现清单和 PPT 审核。
8. 工作台 HTML 读取的是项目仓库中的真实数据，不是 mock。
9. 所有现有测试不回归，新增模块有对应测试。

## 审批门

本设计通过审阅后，按 superpowers 流程编写详细实施计划。
