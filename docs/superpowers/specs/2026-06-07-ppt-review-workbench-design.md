# GPDD PPT审核工作台设计文档

## 目标

在 GP 尽调作业系统的报告层增加一个 PPT 审核工作台。该工作台用于把系统生成的候选报告页，经过人工审核后选择性纳入最终报告。

本功能不是简单的 PPT 预览器，而是报告出稿控制台。它需要同时解决四件事：

1. 从历史尽调报告中抽取 GPDD 报告内容模板。
2. 从参考 PPT 中抽取视觉模板，包括背景、版式、字体、颜色、图表、图片使用方式。
3. 基于当前项目数据生成候选 PPT 页。
4. 支持人工逐页审核，并决定是否加入最终报告。

## 输入材料

### GPDD报告样本

用于抽取 GP 财务尽调报告的章节结构、页型和内容表达：

- `20260302创新工场尽职调查报告-V8 (1).pptx`
- `国汽智联财务尽职调查报告0212-AC.pptx`
- `某集成电路领域子基金管理人尽调报告 (1).pptx`

### 视觉参考PPT

用于抽取页面视觉规范：

- `/Users/jinkunxiao/Downloads/slides_20260605014724.pptx`

已识别的视觉特征包括：

- 页面比例：16:9 宽屏。
- 页数：46 页。
- 母版结构：单母版、单版式，但页面内元素组合丰富。
- 主字体：`Noto Sans SC`。
- 辅助字体：少量 `Courier New`、`Georgia`。
- 主色：深蓝 `00153D`、亮蓝 `009CDE`、灰色 `63666A`、白色 `FFFFFF`。
- 辅助色：绿色、红色、橙色用于状态、风险、强调和差异提示。
- 常见页型：标准论证页、图文页、高密度矩阵页、表格页、封面/大标题页。
- 资源特征：大量 PNG 图片资源，少量 JPEG 图片资源，图表多为形状/文本/图片组合，而不是 Office 原生 chart 对象。

## 产品定位

PPT审核工作台位于报告层，连接报告中间件和最终 PPT 导出。

它的定位是：

- 系统负责生成候选页面、整理证据、提示风险、套用模板。
- 人负责审核判断、决定页面取舍、修改结论口径、控制最终报告范围。

最终报告只能由审核通过并明确标记为“加入最终报告”的页面组成。

## 设计原则

1. **视觉模板是硬约束**
   - 生成页必须继承参考 PPT 的背景、字体、颜色、页眉、页脚、标题区、内容区、卡片/矩阵/表格样式。
   - 不允许生成风格漂移明显的“默认 PowerPoint 风格”页面。

2. **内容模板和视觉模板分离**
   - 内容模板来自 GPDD 历史报告，回答“这一页应该讲什么”。
   - 视觉模板来自参考 PPT，回答“这一页应该长什么样”。
   - 一个内容页型可以映射多个视觉页型。

3. **先生成候选页，不直接生成终稿**
   - 系统生成的每一页都是 `SlideDraft`。
   - 只有人工审核通过后，才进入 `FinalReportManifest`。

4. **逐页审核，保留证据**
   - 每页都必须显示来源数据、引用证据、生成理由、风险提示和缺失项。
   - 审核动作必须留痕。

5. **第一版重在可控出稿，不做复杂在线编辑**
   - 第一版优先实现模板抽取、候选页生成、HTML 审核台、审核结果保存和最终页清单。
   - 页内像素级编辑可以放到后续版本。

## 功能模块

### 1. PPT模板抽取器

负责读取 GPDD 报告样本和视觉参考 PPT，生成两类模板。

#### 内容模板

从历史尽调报告中抽取：

- 章节顺序。
- 页标题。
- 页类型。
- 常见表格字段。
- 风险发现表达。
- 附录明细类型。
- 报告摘要和结论页的组织方式。

建议的 GPDD 内容页型包括：

- 封面页。
- 目录页。
- 报告摘要页。
- 主要发现页。
- 交易背景页。
- 管理人基本情况页。
- 股权结构和组织架构页。
- 团队与激励页。
- 制度与内控页。
- 在管基金概览页。
- 基金业绩复算页。
- 项目投资情况页。
- 项目退出和分红页。
- 估值复核页。
- 财务报表分析页。
- 管理费复核页。
- 资本账户复核页。
- 开放问题页。
- 附录页。

#### 视觉模板

从参考 PPT 中抽取：

- 画布尺寸。
- 页面背景。
- 主字体和字号层级。
- 色板。
- 页眉和页脚。
- 标题区布局。
- 内容栅格。
- 卡片样式。
- 表格样式。
- 风险标签样式。
- 数字指标样式。
- 图文组合样式。
- 图片遮罩、裁切和占位方式。
- 分章页和过渡页样式。

第一版不要求还原所有动画和高级效果，但必须保证静态版式、字体、颜色和页面密度接近参考 PPT。

### 2. 模板库

模板库由三层组成：

1. `VisualTheme`
   - 记录字体、颜色、背景、页面尺寸、统一页眉页脚和基础组件样式。

2. `SlideLayoutTemplate`
   - 记录页面布局，例如封面、大标题页、三栏矩阵页、左右图文页、表格页、发现列表页。

3. `GPDDContentTemplate`
   - 记录 GPDD 报告语义页型，例如“在管基金概览”“估值复核”“管理费复算”。

页面生成时，由 `GPDDContentTemplate` 选择合适的 `SlideLayoutTemplate`，再套用 `VisualTheme`。

### 3. 候选页生成器

候选页生成器根据当前项目的数据层和计算层结果，生成一组 `SlideDraft`。

每个 `SlideDraft` 应包含：

- 页面 ID。
- 所属章节。
- 内容页型。
- 视觉页型。
- 页面标题。
- 页面摘要。
- 主体内容。
- 表格或图表数据。
- 风险发现。
- 证据引用。
- 缺失资料。
- 系统生成理由。
- 初始建议：建议加入、建议仅留底稿、建议补资料、建议人工判断。

### 4. PPT审核工作台

工作台采用三栏布局。

#### 左侧：报告结构与页面列表

显示：

- 报告章节。
- 每章候选页数量。
- 已加入终稿页数。
- 待审核页数。
- 待补资料页数。
- 被驳回页数。

页面状态用颜色和标签提示。

#### 中间：PPT页面预览

显示：

- 按参考 PPT 风格渲染的候选页。
- 页码。
- 当前视觉模板名称。
- 当前内容模板名称。

第一版可以使用 HTML 预览模拟 PPT 页面，后续再升级为真实 PPT 渲染缩略图。

#### 右侧：审核面板

显示：

- 该页为什么生成。
- 该页使用了哪些数据。
- 证据来源列表。
- 关联风险发现。
- 缺失资料或低置信度内容。
- 审核意见输入框。
- 是否加入最终报告。

审核动作包括：

- 加入最终报告。
- 不加入最终报告，仅保留底稿。
- 退回重写。
- 要求补充资料。
- 合并到其他页面。
- 锁定页面。

### 5. 最终报告清单

最终报告不直接读取全部候选页，而是读取 `FinalReportManifest`。

`FinalReportManifest` 记录：

- 最终报告页序。
- 页面 ID。
- 页面标题。
- 所属章节。
- 使用的内容模板。
- 使用的视觉模板。
- 审核状态。
- 审核人。
- 审核时间。
- 是否锁定。
- 是否允许导出。
- 证据完整性状态。

导出 PPT 时，只导出 `FinalReportManifest` 中审核通过的页面。

## 数据对象

### VisualTheme

- `theme_id`
- `name`
- `source_ppt_path`
- `slide_width`
- `slide_height`
- `primary_font`
- `secondary_fonts`
- `palette`
- `background_styles`
- `title_styles`
- `body_styles`
- `table_styles`
- `chart_styles`
- `image_styles`

### SlideLayoutTemplate

- `layout_id`
- `name`
- `source_slide_ids`
- `layout_type`
- `regions`
- `title_region`
- `content_regions`
- `image_regions`
- `table_regions`
- `risk_badge_regions`
- `density_level`

### GPDDContentTemplate

- `content_template_id`
- `name`
- `report_section`
- `required_data_objects`
- `optional_data_objects`
- `recommended_layout_types`
- `default_title_pattern`
- `default_narrative_pattern`
- `required_evidence_types`

### SlideDraft

- `slide_id`
- `project_id`
- `section_id`
- `content_template_id`
- `layout_id`
- `title`
- `subtitle`
- `body_blocks`
- `tables`
- `charts`
- `images`
- `findings`
- `evidence_refs`
- `missing_inputs`
- `generation_reason`
- `suggested_decision`
- `review_status`

### SlideReview

- `slide_id`
- `reviewer`
- `decision`
- `include_in_final`
- `review_comment`
- `requested_changes`
- `reviewed_at`

### FinalReportManifest

- `project_id`
- `report_version`
- `slides`
- `created_at`
- `created_by`
- `export_status`

## 状态流转

```mermaid
flowchart LR
  A["系统生成候选页"] --> B["待审核"]
  B --> C["加入最终报告"]
  B --> D["仅保留底稿"]
  B --> E["退回重写"]
  B --> F["要求补资料"]
  E --> A
  F --> A
  C --> G["最终报告清单"]
  G --> H["导出最终PPT"]
```

## 端到端流程

```mermaid
flowchart LR
  A["GPDD历史报告"] --> C["内容模板抽取"]
  B["视觉参考PPT"] --> D["视觉模板抽取"]
  C --> E["模板库"]
  D --> E
  F["当前项目数据"] --> G["候选页生成"]
  E --> G
  G --> H["PPT审核工作台"]
  H --> I["最终报告清单"]
  I --> J["最终PPT导出"]
  H --> K["底稿与审核日志"]
```

## 第一版范围

第一版建议实现以下内容：

1. 从参考 PPT 抽取 `VisualTheme`。
2. 从参考 PPT 识别基础 `SlideLayoutTemplate`。
3. 从历史 GPDD 报告抽取 `GPDDContentTemplate`。
4. 生成候选页清单。
5. 生成 HTML 版 PPT 审核工作台。
6. 支持逐页选择“加入最终报告”。
7. 保存 `SlideReview` 和 `FinalReportManifest`。
8. 根据最终报告清单输出一份报告大纲或 PPT 导出输入文件。

暂不做：

- 在线拖拽编辑。
- PPT 动画还原。
- Office 原生图表深度编辑。
- 多人实时协作。
- 权限系统。

## 验收标准

1. 系统能读取参考 PPT，并输出字体、色板、页面比例和基础页型。
2. 系统能读取 GPDD 样本报告，并输出内容页型。
3. 系统能生成候选报告页列表。
4. 审核工作台能展示候选页预览、证据、风险发现和审核动作。
5. 用户可以逐页决定是否加入最终报告。
6. 系统能保存最终报告清单。
7. 终稿导出逻辑只使用已审核通过的页面。
8. 生成页面的视觉风格必须遵循参考 PPT 的字体、色彩、背景和版式密度。

## 后续增强

1. 真实 PPT 缩略图渲染。
2. 基于参考 PPT 的母版复制和真实 PPTX 生成。
3. 页内模块级审核。
4. 审核意见驱动页面自动重写。
5. 多版本报告对比。
6. 合伙人终审视图。
7. 与 Word 报告、底稿包和问题清单联动。
