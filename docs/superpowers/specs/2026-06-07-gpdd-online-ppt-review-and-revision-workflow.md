# GPDD在线PPT生成与审校工作流设计文档

## 目标

重构 GPDD 系统的报告层，使其从“静态报告审核台”升级为“在线 PPT 生成与审校工作流”。系统需要从底层资料和结构化数据中抽取内容，先完成资料适配评估，再按照模板生成 16:9 HTML PPT 页面；用户可以在线预览每一页，在旁边添加评论，系统根据评论生成修改建议，人工确认后再应用修改。

本设计替代之前偏静态的 PPT 审核台方案，作为后续报告层实施的主设计。

## 已确认范围

用户确认的第一版边界：

1. **在线预览方式：A**
   - 使用 HTML 16:9 页面预览。
   - 第一版不直接生成真实 PPTX。

2. **评论驱动修改方式：A**
   - 评论先生成“修改建议”。
   - 人工确认后再改页面。
   - 系统不得根据评论自动无确认改写终稿内容。

3. **资料适配评估粒度：A+B+C**
   - 页级评估。
   - 模块级评估。
   - 证据级评估。

## 核心原则

1. **先评估，再生成**
   - 每页 PPT 生成前，必须判断资料是否足够支撑该页。
   - 资料不足的页面不能直接进入候选终稿，应进入“待补资料”或“需人工判断”。

2. **每页必须来自模板**
   - 不允许自由排版。
   - 每页必须绑定一个页面模板、一个内容模板和一组数据绑定规则。

3. **在线预览是真正的 PPT 页面预览**
   - HTML 页面应固定 16:9，按 PPT 页面逻辑排版。
   - 页面不是普通网页文章，也不是 Markdown 报告。

4. **评论不等于修改**
   - 用户评论进入 `Comment`。
   - 系统根据评论生成 `RevisionProposal`。
   - 只有人工确认后，才形成 `AppliedRevision` 并更新页面。

5. **证据链必须可追溯**
   - 每个关键数字、判断句和结论条都应能连接到底层文件、表格、页码、sheet、单元格或系统测算。
   - 无法追溯的内容需要降级措辞或标记补资料。

6. **语言保持案例报告风格**
   - 标题用结论句。
   - 语气审慎、客观、可核验。
   - 不使用营销化、情绪化或过度判断语言。

## 端到端流程

```mermaid
flowchart LR
  A["底层资料/结构化数据"] --> B["资料适配评估"]
  B --> C["报告模块生成"]
  C --> D["模板匹配"]
  D --> E["HTML 16:9 PPT页面"]
  E --> F["在线预览"]
  F --> G["右侧评论"]
  G --> H["修改建议"]
  H --> I["人工确认"]
  I --> J["应用修改"]
  J --> K["最终报告清单"]
```

## 工作台布局

### 左侧：页面导航

左侧显示：

- 报告章节。
- 页面缩略图。
- 页面状态。
- 资料评估状态。
- 评论数量。
- 是否加入最终报告。

页面状态包括：

- `not_generated`
- `assessment_failed`
- `ready_to_generate`
- `generated`
- `commented`
- `revision_proposed`
- `revision_applied`
- `approved_for_final`
- `needs_more_evidence`

### 中间：在线PPT预览

中间区域显示当前页 HTML PPT：

- 固定 16:9。
- 默认渲染为 1920x1080 逻辑画布。
- 支持缩放适配浏览器窗口。
- 页面必须完整显示标题、结论条、主体模块、来源条和页码。
- 页面溢出时必须拆页，不能缩小到不可读字号。

### 右侧：评估、评论和修改建议

右侧面板包含三个 tab：

1. **资料评估**
   - 页级评估结果。
   - 模块级评估结果。
   - 证据级评估结果。
   - 缺失资料和建议补充项。

2. **评论**
   - 用户评论列表。
   - 评论对象：整页、标题、结论条、模块、表格、图表、来源条。
   - 评论状态：待处理、已生成建议、已应用、已驳回。

3. **修改建议**
   - 系统根据评论生成的建议。
   - 展示原文、建议改文、修改原因、影响模块、证据影响。
   - 用户可选择应用或驳回。

## 资料适配评估

资料适配评估发生在页面生成前，也可以在评论修改后重新运行。

### 页级评估 PageAssessment

页级评估回答：

- 这页是否应该生成？
- 这页属于哪个报告章节？
- 需要哪些资料？
- 当前资料是否足够？
- 是否可以进入候选报告？
- 如果不能生成，缺什么？

字段：

- `page_id`
- `template_id`
- `section_id`
- `required_inputs`
- `available_inputs`
- `missing_inputs`
- `assessment_status`
- `confidence`
- `recommendation`

状态：

- `ready`
- `partial`
- `blocked`
- `manual_review_required`

### 模块级评估 ModuleAssessment

模块级评估回答：

- 这个页面模块是否能生成？
- 模块需要哪些字段？
- 字段是否完整？
- 模块能否进入页面？
- 需要降低判断强度吗？

模块包括：

- 标题。
- 副标题。
- 结论条。
- KPI 卡片。
- 表格。
- 图表。
- 风险发现。
- 来源条。

字段：

- `module_id`
- `module_type`
- `required_fields`
- `available_fields`
- `missing_fields`
- `evidence_status`
- `language_risk`
- `assessment_status`

### 证据级评估 EvidenceAssessment

证据级评估回答：

- 每个数字来自哪里？
- 每句判断有哪些证据支持？
- 证据强度如何？
- 是否存在资料冲突？
- 是否需要标注“基于现有资料”“需进一步核验”？

字段：

- `evidence_id`
- `claim_id`
- `claim_text`
- `source_file`
- `source_pointer`
- `source_type`
- `evidence_strength`
- `freshness`
- `conflict_status`
- `language_guidance`

证据强度：

- `high`: 审计报告、正式财务报表、基金运营报告、协议、底稿可复算数据。
- `medium`: 管理人提供表格、访谈后补材料、可交叉验证资料。
- `low`: 访谈口径、截图、未完整闭环资料。
- `missing`: 未找到支撑证据。

## 模板体系

每页由三类模板共同决定。

### VisualTemplate

回答“这一页长什么样”：

- 画布比例。
- 字体。
- 色板。
- 标题区。
- 结论条。
- 主体区。
- 图表卡。
- 表格样式。
- 来源条。
- 页码。

第一版默认使用 RSM Consulting PPT 风格：

- 白底。
- 亮蓝结论标题。
- 左上 RSM 三色短条。
- 右上章节胶囊。
- 浅灰结论条。
- 白色图表卡。
- 蓝、深蓝、灰为主色。
- 来源条弱灰显示。

### ContentTemplate

回答“这一页讲什么”：

- 管理人概览页。
- 股权和组织架构页。
- 团队与激励页。
- 在管基金概览页。
- 基金业绩页。
- 项目投资页。
- 估值复核页。
- 财务报表分析页。
- 管理费复核页。
- 资本账户复核页。
- 风险发现页。
- 开放问题页。
- 附录明细页。

### DataBindingRule

回答“这一页从哪里取资料”：

- 输入实体。
- 必需字段。
- 可选字段。
- 支撑证据类型。
- 缺失时的降级规则。
- 生成失败时的提示。

示例：

```text
模板：gpdd_fund_performance_page
必需字段：
- 基金名称
- 认缴规模
- 实缴金额
- 已分配金额
- NAV
- DPI 或可复算现金流

可选字段：
- TVPI
- Net IRR
- Gross IRR
- 未退出项目估值
- 退出项目数量

缺失规则：
- 缺 DPI 但有分配和实缴：系统复算 DPI
- 缺 NAV：允许生成但标记估值资料不足
- 缺基金名称或实缴金额：页面 blocked
```

## 评论与修改建议

### Comment

评论记录用户意图，但不直接修改页面。

字段：

- `comment_id`
- `page_id`
- `target_type`
- `target_id`
- `comment_text`
- `commenter`
- `created_at`
- `status`

`target_type` 可选：

- `page`
- `title`
- `takeaway`
- `module`
- `table`
- `chart`
- `source_note`

### RevisionProposal

系统根据评论生成修改建议。

字段：

- `proposal_id`
- `comment_id`
- `page_id`
- `target_type`
- `target_id`
- `original_text`
- `proposed_text`
- `revision_reason`
- `evidence_impact`
- `language_impact`
- `status`

状态：

- `proposed`
- `approved`
- `rejected`
- `applied`

### AppliedRevision

只有人工确认后才生成。

字段：

- `revision_id`
- `proposal_id`
- `applied_by`
- `applied_at`
- `affected_page_id`
- `affected_module_id`
- `before_snapshot`
- `after_snapshot`

## 修改建议规则

系统生成建议时需要遵守：

1. 不新增没有证据支持的事实。
2. 不把低强度证据写成确定性结论。
3. 不删除来源条。
4. 不改变页面模板结构，除非评论明确要求“拆页”“换版式”。
5. 若评论要求补充新事实，但底层资料不存在，应生成“需补资料”建议，而不是编造内容。

示例：

```text
用户评论：
标题太武断，改得审慎一点。

系统建议：
原文：部分基金 DPI 仍处于较低水平，退出节奏存在明显压力。
建议：基于现有资料，部分基金 DPI 处于较低水平，退出节奏仍需持续核验。
原因：当前证据来自项目资料室和系统复算，适合审慎表达，不宜使用“明显压力”。
证据影响：不改变事实，仅调整判断强度。
```

## 页面生成流程

1. 读取项目资料和结构化抽取结果。
2. 根据报告章节选择 `ContentTemplate`。
3. 根据页面模板读取 `DataBindingRule`。
4. 执行页级、模块级、证据级资料评估。
5. 对 `ready` 和 `partial` 页面生成 HTML PPT。
6. 对 `blocked` 页面生成待补资料卡，不生成正式页面。
7. 用户在线预览页面。
8. 用户添加评论。
9. 系统生成修改建议。
10. 用户确认应用。
11. 页面重新渲染。
12. 最终进入报告清单。

## 数据对象

第一版需要新增或重构以下对象：

- `SlidePage`
- `SlideModule`
- `PageAssessment`
- `ModuleAssessment`
- `EvidenceAssessment`
- `Comment`
- `RevisionProposal`
- `AppliedRevision`
- `VisualTemplate`
- `ContentTemplate`
- `DataBindingRule`
- `PageRenderSnapshot`

## 与现有设计关系

本设计保留已有多项目工作区、报告中间件和 HTML 16:9 页面方向，但重构报告层重点：

- 从“审核是否加入最终报告”升级为“评估、生成、预览、评论、建议、确认、修改”的完整闭环。
- 从“页面级审核”为主，升级为页级、模块级、证据级资料评估。
- 从“评论记录”为主，升级为评论驱动修改建议，但人工确认后才应用。
- 从“候选页生成”为主，升级为模板绑定和资料适配先行。

## 第一版验收标准

1. 系统能为每页生成资料适配评估。
2. 页级评估能判断页面是否 ready、partial、blocked 或 manual review。
3. 模块级评估能指出缺失字段和语言风险。
4. 证据级评估能列出每个关键 claim 的来源和证据强度。
5. 系统能按模板生成 16:9 HTML PPT 页面。
6. 页面可在工作台中在线预览。
7. 用户能对整页或模块添加评论。
8. 系统能基于评论生成修改建议。
9. 修改建议需展示原文、建议改文、原因和证据影响。
10. 只有人工确认后，修改才应用到页面。
11. 修改后页面能重新渲染。
12. 最终报告清单只纳入已确认页面。

## 暂不包含

第一版不包含：

- 真实 PPTX 生成。
- 多人实时协同评论。
- 权限系统。
- 在线拖拽排版。
- 全自动无确认改写页面。
- 对 Word 报告同步修改。

## 后续路线

第二阶段：

- 将 HTML 页面渲染为缩略图。
- 支持评论定位到页面坐标区域。
- 支持页面版本对比。

第三阶段：

- 生成真实 PPTX。
- 保留关键文字、表格、图表可编辑性。
- 将评论和修改建议同步到 PPT speaker notes 或备注层。

第四阶段：

- 多人协同审阅。
- 合伙人终审视图。
- 报告语言风格自动评分。
- 模板回归测试和视觉 QA。
