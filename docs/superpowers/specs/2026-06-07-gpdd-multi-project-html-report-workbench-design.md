# GPDD多项目HTML报告工作台设计文档

## 目标

设计 GPDD 系统下一阶段能力：支持多个尽调项目并行运行，每个项目拥有独立资料、抽取结果、报告中间件、候选 PPT 页面、审核记录和最终报告清单。系统应能从项目资料中自动抓取对应内容，形成报告各部分模块，并按照规则进入报告候选页。

第一版范围锁定为 **A+B**：

1. 项目台 + HTML 单页 PPT + 页级审核。
2. 页内模块级审核。

第一版暂不直接生成真实 PPTX。HTML 作为 16:9 PPT 页面预览和审核载体，后续再作为真实 PPTX 生成输入。

## 设计原则

1. **多项目隔离**
   - 每个项目必须拥有独立项目目录、资料索引、抽取结果、计算结果、报告页和审核记录。
   - 一个项目的资料、缓存、审核意见不得污染另一个项目。

2. **资料先入中间件，再入页面**
   - 系统不应直接从文件生成 PPT。
   - 文件内容先进入结构化报告中间件，再由报告规则生成候选页。

3. **每一页都是独立 PPT 页面**
   - 每个候选页对应一个独立 HTML 文件。
   - 页面比例固定为 16:9。
   - 页面内容超出容量时必须分页，不得无限缩小字号。

4. **页面必须有设计感**
   - HTML 页面必须按照 RSM Consulting PPT 风格设计。
   - 默认采用 `rsm-insurance-results` 风格，并吸收用户提供参考 PPT 的字体、颜色、密度和页型特点。

5. **语言风格必须贴近案例报告**
   - 页面标题使用结论句。
   - 语言保持财务尽调、咨询报告和审慎核验口径。
   - 判断强度必须匹配证据强度。

6. **人工审核是出稿前置条件**
   - 页面和模块都需要审核状态。
   - 最终报告只能包含审核通过且标记加入终稿的页面和模块。

## 系统结构

```mermaid
flowchart LR
  A["项目台"] --> B["资料层"]
  B --> C["自动抽取层"]
  C --> D["报告中间件"]
  D --> E["HTML单页PPT生成器"]
  E --> F["页级/模块级审核台"]
  F --> G["最终报告清单"]
  G --> H["后续PPTX导出输入"]
```

## 项目台

### 项目目录结构

每个项目使用独立工作区：

```text
projects/
  {project_id}/
    project.json
    data_room/
    inventory/
    extracted/
    calculations/
    report/
    slides/
    reviews/
    final/
```

### 目录职责

| 目录 | 用途 |
|------|------|
| `project.json` | 项目基础信息、客户、目标管理人、报告版本、语言风格锁定 |
| `data_room/` | 原始资料或资料路径映射 |
| `inventory/` | 文件盘点、分类、PPC 匹配、缺失资料清单 |
| `extracted/` | Excel、PPT、Word、PDF 等抽取结果 |
| `calculations/` | 基金业绩、项目业绩、管理费、资本账户、财务分析等复算结果 |
| `report/` | 报告中间件、章节、模块、证据和风险发现 |
| `slides/` | HTML 单页 PPT、页面 JSON、渲染资产 |
| `reviews/` | 页级审核、模块级审核、修改意见 |
| `final/` | 最终报告清单、导出输入和交付记录 |

### 项目对象

`ProjectWorkspace` 应包含：

- `project_id`
- `project_name`
- `client_name`
- `target_manager`
- `base_path`
- `data_room_path`
- `created_at`
- `updated_at`
- `report_language_profile`
- `visual_profile`
- `status`

## 资料自动抽取与报告中间件

### 抽取目标

资料抽取层需要把文件内容映射为报告章节和模块，而不是只做文件摘要。

重点抽取对象：

- 管理人基础信息。
- 股权结构和组织架构。
- 团队、激励、兼职和潜在利益冲突。
- 制度与内控。
- 在管基金清单。
- 基金业绩指标。
- 项目投资、退出、分红和储备项目。
- 估值政策和估值证据。
- 财务报表、审计报告、科目余额表、序时账。
- 管理费收入和计算明细。
- 资本账户和 LP 分配。
- 风险发现和开放问题。

### 报告中间件

报告中间件由章节、模块、证据和生成规则组成。

```text
ReportSection
  ReportModule[]
    EvidenceRef[]
    FindingRef[]
    SourceFact[]
```

### ReportSection

- `section_id`
- `section_name`
- `section_order`
- `required_modules`
- `optional_modules`
- `candidate_slides`
- `review_status`

### ReportModule

- `module_id`
- `section_id`
- `module_type`
- `title`
- `claim`
- `facts`
- `metrics`
- `findings`
- `evidence_refs`
- `source_files`
- `confidence`
- `language_style`
- `include_rule`
- `review_status`

### 模块类型

第一版建议支持：

- `manager_profile`
- `ownership_structure`
- `organization_structure`
- `team_and_incentive`
- `governance_policy`
- `fund_overview`
- `fund_performance`
- `project_portfolio`
- `project_exit_distribution`
- `valuation_review`
- `financial_statement_analysis`
- `management_fee_review`
- `capital_account_review`
- `risk_finding`
- `open_question`
- `appendix_table`

## 加入报告规则

系统应根据规则自动判断模块是否建议进入候选报告页。

### 规则类型

1. **必选模块**
   - 报告摘要、管理人基本情况、投资情况、财务信息、重要风险、附录。

2. **条件模块**
   - 如果存在低 DPI、估值异常、资料缺失、流程证据不足，则生成对应风险页。
   - 如果项目数量较多，则生成项目组合页和附录明细页。
   - 如果管理费数据可抽取，则生成管理费复核页。

3. **人工判断模块**
   - 证据不足、置信度较低、访谈口径与书面材料不一致的内容，进入候选页但标记为“需人工判断”。

4. **底稿保留模块**
   - 信息有用但不适合进入正文报告的内容，保留在底稿或附录候选。

### include_rule

每个模块需要给出建议：

- `must_include`
- `recommended_include`
- `review_required`
- `workpaper_only`
- `exclude`

## HTML单页PPT生成器

### 页面定义

每个页面由一个 `SlideDraft` 表示，并生成独立 HTML。

页面固定为：

- 宽：`1920px`
- 高：`1080px`
- 比例：16:9
- 输出：`slides/{slide_id}/index.html`
- 数据：`slides/{slide_id}/slide.json`

### SlideDraft

- `slide_id`
- `project_id`
- `section_id`
- `slide_order`
- `content_template_id`
- `visual_template_id`
- `html_path`
- `title`
- `subtitle`
- `takeaway`
- `modules`
- `evidence_refs`
- `source_note`
- `overflow_status`
- `pagination_group_id`
- `page_part`
- `review_status`
- `include_in_final`

### 页面拆分原则

每页只证明一个主判断。一个页面可包含多个辅助模块，但不能有多个互相竞争的主结论。

如果内容超出页面容量：

1. 先压缩语言，删除重复解释。
2. 仍超出时，调整为更适合高密度内容的版式。
3. 仍超出时，自动拆成多页。
4. 拆页后每页标题必须保持递进关系。
5. 拆页后每页仍要保留来源条和页码。

### 自动分页规则

根据模块容量估算页面负载：

| 内容类型 | 默认容量 |
|----------|----------|
| 结论条 | 1 条，最多 2-3 行 |
| KPI 卡片 | 3-6 个 |
| 表格 | 正文页最多 8-12 行；超出进入附录或拆页 |
| 风险发现 | 每页 3-5 条 |
| 项目明细 | 正文页最多 6-8 个项目；超出进入附录页 |
| 图表 | 每页 1 个主图，最多 2 个辅助读法 |

容量超限时设置：

- `overflow_status = needs_split`
- `pagination_group_id = 同一组 ID`
- `page_part = 1 / 2 / 3`

### 拆页标题示例

- `部分基金 DPI 处于较低水平，退出进度及估值兑现仍需持续核验（一）`
- `部分基金 DPI 处于较低水平，退出进度及估值兑现仍需持续核验（二）`

## RSM风格HTML模板

### 默认视觉档位

第一版默认使用 `rsm-insurance-results`：

- 白底。
- 左上 RSM 三色短条。
- 亮蓝结论标题。
- 右上浅蓝章节胶囊。
- 浅灰结论条。
- 白色图表卡。
- 蓝、深蓝、灰图表色板。
- 弱灰页脚和来源条。

同时吸收用户参考 PPT 的视觉特征：

- 主字体：`Noto Sans SC`。
- 主色：深蓝、亮蓝、灰、白。
- 允许较高信息密度。
- 支持标准论证页、图文页、高密度矩阵页、表格页、封面/大标题页。

### 第一版模板族

| 模板族 | 用途 |
|--------|------|
| `gpdd_cover` | 项目封面 |
| `gpdd_agenda` | 目录 |
| `gpdd_section_divider` | 章节页 |
| `gpdd_executive_summary` | 报告摘要和主要发现 |
| `gpdd_finding_grid` | 风险发现矩阵 |
| `gpdd_chart_card` | 图表 + 结论条 |
| `gpdd_table_page` | 关键表格页 |
| `gpdd_profile_page` | 管理人/团队/制度说明 |
| `gpdd_process_review` | 流程和证据链复核 |
| `gpdd_appendix_table` | 附录明细 |

### 模板要求

每个 HTML 模板必须：

- 固定 16:9 画布。
- 使用统一 CSS token。
- 不保留示例文字。
- 支持来源条。
- 支持页码。
- 支持模块状态标记。
- 支持溢出检测。

## 页级与模块级审核

### 页级审核

页级审核决定整页是否进入最终报告。

状态：

- `draft`
- `needs_review`
- `approved_for_final`
- `workpaper_only`
- `rejected`
- `needs_more_evidence`
- `locked`

动作：

- 加入最终报告。
- 仅保留底稿。
- 退回重写。
- 要求补资料。
- 锁定页面。

### 模块级审核

模块级审核决定页面内部某个模块是否保留。

模块可以是：

- 结论条。
- 发现卡片。
- KPI 卡片。
- 表格。
- 图表。
- 来源说明。
- 开放问题。

模块审核状态：

- `module_pending`
- `module_approved`
- `module_removed`
- `module_rewrite_requested`
- `module_evidence_required`

### SlideReview

- `slide_id`
- `reviewer`
- `decision`
- `include_in_final`
- `comment`
- `reviewed_at`

### ModuleReview

- `slide_id`
- `module_id`
- `reviewer`
- `decision`
- `include_in_final`
- `comment`
- `reviewed_at`

## 最终报告清单

最终报告清单只包含审核通过的页面和模块。

### FinalReportManifest

- `project_id`
- `report_version`
- `slides`
- `created_at`
- `created_by`
- `export_status`

每个 slide 条目包括：

- `slide_id`
- `slide_order`
- `title`
- `html_path`
- `included_modules`
- `excluded_modules`
- `review_status`
- `source_note`

最终导出规则：

1. 页面必须为 `approved_for_final` 或 `locked`。
2. 页面内模块必须为 `module_approved`。
3. 被移除模块不得进入终稿。
4. 每页必须保留来源条。
5. 有 `needs_more_evidence` 状态的页面不得进入最终报告。

## 语言风格

语言需要与案例报告和 RSM 咨询材料保持一致。

### 标题规则

每页标题必须是结论句，而不是主题词。

不建议：

- `管理人基本情况`
- `基金业绩`
- `财务数据`

建议：

- `管理人已形成较完整的基金管理架构，但核心团队稳定性仍需结合后续项目推进持续观察`
- `部分基金 DPI 仍处于较低水平，退出节奏和未退出项目估值兑现是后续核验重点`
- `管理费收入与在管基金规模存在较强关联，收入持续性取决于后续募资和退出安排`

### 审慎表达

使用：

- `基于现有资料`
- `初步观察显示`
- `需进一步核验`
- `尚需结合补充资料判断`
- `未见充分证据支持`

避免：

- `明显较差`
- `严重不足`
- `非常优秀`
- `确定存在问题`
- `大概率`

### 来源规则

每页必须有来源条：

```text
数据来源：项目资料室 · 管理人提供资料 · RSM 整理
```

如为系统测算：

```text
数据来源：项目资料室 · RSM 测算
```

如为访谈：

```text
资料来源：访谈纪要 · 管理人提供资料 · RSM 整理
```

## 第一版产物

第一版应交付：

1. 项目工作区结构。
2. 项目级资料扫描和抽取输出。
3. 报告中间件 JSON。
4. HTML 单页 PPT 数据结构。
5. RSM 风格 HTML 模板族。
6. 自动分页规则。
7. 页级审核记录。
8. 模块级审核记录。
9. 最终报告清单。
10. 一个可打开的 HTML 审核工作台。

## 暂不包含

第一版不包含：

- 登录和权限系统。
- 多人实时协作。
- 真实 PPTX 导出。
- 在线拖拽编辑。
- AI 自动改写审核意见。
- 完整数据库迁移。

这些能力可在 HTML 工作台验证完成后进入后续阶段。

## 验收标准

1. 系统可以创建多个项目工作区。
2. 每个项目拥有独立资料、抽取结果、报告中间件和审核记录。
3. 系统能从资料中自动生成报告模块。
4. 系统能按照规则把模块加入候选报告页。
5. 每个候选页都是独立 16:9 HTML 页面。
6. 内容超出页面容量时能自动拆页。
7. HTML 页面符合 RSM Consulting PPT 风格。
8. 页面语言风格与 GPDD 案例报告一致。
9. 用户可以做页级审核。
10. 用户可以做模块级审核。
11. 最终报告清单只包含审核通过的页面和模块。
12. 每页保留来源条和证据引用。

## 后续路线

### 第二阶段

- 将 HTML 页面渲染为缩略图。
- 增加页面排序和章节导航。
- 支持审核意见驱动页面重写。
- 增加关键页视觉 QA。

### 第三阶段

- 基于 HTML 页面生成真实 PPTX。
- 保留标题、正文、表格和图表的可编辑性。
- 建立 RSM 风格模板回归测试。

### 第四阶段

- 增加多用户权限。
- 增加项目版本管理。
- 增加报告对比和合伙人终审视图。
