# GPDD — GP 尽调作业系统

GPDD (GP Due Diligence) 是一套人机协同的私募股权基金管理人尽职调查作业系统。它面向 GP 投资和 FOF 团队的尽调实务，把资料整理、数据抽取、业绩复算、风险发现和报告骨架生成等可标准化的环节交给系统，把专业判断（风险定级、最终措辞）留给人工。

> ⚠️ 这是研究/原型阶段的代码，不构成投资建议。所有规则阈值、模板内容应由使用方按自身机构方法论调整。

---

## 系统能力

```
资料室扫描 → 内容抽取 → 业绩复算 → 数据校验 → 风险发现 → 报告中间件 → 幻灯片生成 → 审核工作台
```

按照 GPDD 业务领域分层：

- **文件层** (`file_layer.py`)：扫描资料室、按 9 大类自动归类、与 PPC 资料需求清单匹配
- **数据层** (`excel_extractors.py`, `ppt_extractors.py`, `models.py`)：从 Excel/PPT 中抽取基金记录、项目记录、财务报表（资产负债 / 利润 / 现金流），支持中英文模糊匹配的列名和 Sheet 名
- **计算层** (`calculations.py`, `validators.py`, `assessment_engine.py`)：DPI / TVPI / MOC / XIRR 复算，管理费多年计算，跨文件数据勾稽
- **报告层** (`report_middleware.py`, `report_builder.py`, `html_slide_planner.py`, `rsm_html_renderer.py`)：基于 5 个标准报告章节和 19 种 GPDD 标准幻灯片模板生成 16:9 HTML 演示文稿
- **审核层** (`review_workbench.py`, `unified_workbench.py`)：浏览器内的页级 + 模块级审核工作台，记录采纳/驳回决策
- **基础设施** (`security.py`, `llm_client.py`, `db.py`)：数据分级与角色权限、审计日志、LLM 客户端抽象、SQLite 持久化

完整设计文档：[`docs/superpowers/specs/`](docs/superpowers/specs/) 和实施计划：[`docs/superpowers/plans/`](docs/superpowers/plans/)。

---

## 快速开始

```bash
# 1. 安装依赖（Python 3.11+）
pip install -e .

# 2. 初始化一个项目
python -m gpdd_os.cli init \
    --project-id demo \
    --project-name "示例尽调项目" \
    --client-name "示例客户" \
    --target-manager "示例管理人" \
    --data-room /path/to/your/data_room \
    --projects-dir outputs/projects

# 3. 跑完整流水线
for step in scan extract calculate validate findings middleware plan_slides; do
  python -m gpdd_os.cli run --project demo --step $step --projects-dir outputs/projects
done

# 4. 生成可视化 Dashboard
python -m gpdd_os.dashboard_builder \
    --projects-dir outputs/projects \
    --project-id demo \
    --output dashboard.html
```

打开 `dashboard.html` 即可看到：

- **项目概览**：处理流程进度 + 流水线执行摘要
- **资料室**：151 个文件按类归集，文件解析状态分布
- **基金/项目数据**：从 Excel 抽取的记录 + 系统复算的 DPI/MOC/TVPI
- **业绩复算**：含交互式管理费复算器
- **财务报表**：资产负债表 / 利润表 / 现金流量表
- **风险发现**：按 5 条可配置规则识别的发现
- **报告**：5 个章节骨架
- **幻灯片**：按 19 种 GPDD 标准模板生成的 16:9 HTML 幻灯片（封面 / 目录 / 摘要 / 主要发现 / 交易背景 / 管理人基本情况 / 股权结构 / 团队 / 制度 / 基金概览 / 业绩复算 / 项目投资 / 退出分红 / 估值复核 / 财务分析 / 管理费 / 资本账户 / 开放问题 / 附录）
- **系统设置**：发现规则配置、LLM 状态、数据分级与角色权限、操作审计日志

---

## 架构亮点

### 19 种 GPDD 标准幻灯片模板

[`gpdd_os/slide_templates.py`](gpdd_os/slide_templates.py) 定义了全套尽调报告所需页面类型，每个模板声明：所属章节、版式（cover/toc/summary/table/finding_grid/image_text/content/appendix）、必需的数据源、缺数据时的占位文本。

无论 data room 有多完整，系统都会生成完整的 19 页骨架——数据齐全的页正常渲染，数据缺失的页带"待补充"徽章并提示补什么。

### 多版式 RSM 风格渲染

[`gpdd_os/rsm_html_renderer.py`](gpdd_os/rsm_html_renderer.py) 为每种版式提供独立 HTML/CSS：

- **cover**：大字标题 + 项目元数据
- **toc**：圆形序号目录
- **summary**：关键指标卡片网格
- **table**：RSM 海军蓝表头数据表
- **finding_grid**：2x2 风险卡片（高/中/低三种配色）
- **content / image_text / appendix**：分别处理文本、图文混排、附录密集表

所有页都带 RSM 品牌元素：顶部三色横条、蓝色标题区、绿色边框 takeaway bar、底部 RSM 水印和页码。

### 可配置的发现规则

[`gpdd_os/finding_rules.json`](gpdd_os/finding_rules.json) 把硬编码阈值外化为 JSON，支持按基金类型覆盖：

```json
{
  "rule_id": "low_dpi",
  "default_threshold": 0.5,
  "overrides": {
    "early_stage_vc": 0.3,
    "buyout": 0.8
  }
}
```

### 结构化错误跟踪

每个流水线步骤生成 `step_summary.json`，记录总数 / 成功 / 失败 / 错误明细 / 耗时，前端 Dashboard 直接读取并渲染——告别 `except: pass` 静默吞错。

### 安全与权限

[`gpdd_os/security.py`](gpdd_os/security.py) 实现 4 级数据分级（公开 / 内部 / 机密 / 绝密）、6 种角色（管理员 / 合伙人 / 项目经理 / 分析师 / 外部顾问 / 观察者）、操作审计日志。Dashboard 设置页可切换角色查看权限矩阵。

---

## 项目结构

```
gpdd_os/                 # 核心代码
├── file_layer.py        # 资料盘点与 PPC 匹配
├── excel_extractors.py  # Excel 模糊匹配抽取（含财务报表）
├── ppt_extractors.py    # PPT 文本与章节抽取
├── models.py            # 数据模型（FundRecord、ProjectRecord 等）
├── calculations.py      # 业绩指标复算
├── validators.py        # 数据校验
├── report_builder.py    # 风险发现规则引擎
├── report_middleware.py # 报告中间件：数据 → 章节模块
├── slide_templates.py   # 19 种 GPDD 标准幻灯片模板
├── html_slide_planner.py# 幻灯片规划与分页
├── rsm_html_renderer.py # 多版式 RSM 渲染器
├── pipeline.py          # 流水线调度
├── cli.py               # 命令行入口
├── dashboard_builder.py # 静态 Dashboard 生成器
├── security.py          # 数据分级、权限、审计
├── llm_client.py        # LLM 客户端抽象层
└── db.py                # SQLite 持久化层

tests/                   # 30+ 测试模块
docs/superpowers/        # 设计文档与实施计划
gpdd-dashboard.html      # Dashboard 模板（注入 GPDD_DATA 后即可用）
```

---

## 开发与测试

```bash
# 运行测试
python -m pytest tests/

# 模块导入冒烟测试（无需 pytest）
PYTHONPATH=. python3 -c "
import gpdd_os.pipeline, gpdd_os.dashboard_builder, gpdd_os.rsm_html_renderer
print('OK')
"
```

---

## 路线图

已完成（v0.1）：
- 文件分类与 PPC 匹配
- Excel/PPT 内容抽取（含模糊 Sheet 名 + 列名匹配）
- 财务报表（资产负债 / 利润 / 现金流）抽取
- DPI / TVPI / MOC 复算 + 数据校验
- 5 条可配置发现规则
- 19 种 GPDD 标准幻灯片模板 + 多版式 HTML 渲染
- 浏览器内审核工作台
- 数据分级与角色权限
- 操作审计日志
- 静态 Dashboard 生成器

下一步：
- LLM 集成（管理人评价、访谈纪要解析）
- PPTX 导出
- 真正的资本账户与管理费多 LP 复核
- 多项目协作与权限管理
- SQLite → PostgreSQL 迁移

---

## License

This codebase is a research prototype. License terms to be added.

