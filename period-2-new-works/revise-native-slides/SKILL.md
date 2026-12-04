---
name: revise-native-slides
description: 基于实际起始 PPTX 做授权范围内的学术编辑，包括标题、文本、表格、图表数据及备注，也可按要求用真实模板原创幻灯片。
---

# 学术 PPT 编辑

1. 读取当前任务的 `/input/task.md`、`/input/case.json`、实际原件及 `output_contract`，先定交付物、允许的改动及输出规格。运行 `python3 <SKILL目录>/run.py inspect`，在 `/app/work/inventory.json` 查看原文、表行、PDF 和原生文件结构。
2. 建立逐条编辑记录，包含原文、替换值、具体页与对象、来源依据。碰到同一句重复，用段落号和出现次数明确范围。原生图表数值要核对分类、系列、原始工作簿和缓存。 按 [METHOD.md](METHOD.md) 从当前输入写 `/app/work/plan.json`。
3. 运行 `python3 <SKILL目录>/run.py build`。打开实际 SVG 或 PPTX 与导出的 PDF、PNG，按页面或面板目检。重新打开源包和结果，核对对象数、原始主题、其他页、备注和嵌入工作簿。比较包内实际改动清单。针对受到影响的整页做真实渲染。
4. 根据页面复核修正计划并复跑。比较原始数据与 `source-ledger.json` 以及实际改动记录。用 `python3 <SKILL目录>/run.py finish` 完成任务。若 `contract-review.json` 列出原始合同差异，依据实际工作产物写入 `/app/work/fields.json`，用 `finish --fields /app/work/fields.json` 补齐当前案例特有字段。字段类型与原合同不同时，按合同整合实际交付的路径、位置和状态，再验证 JSON。材料缺失时说明对应对象、页或行与影响。

目标是实物、来源和交付合同一起成立。可编辑源、实渲染和可核验记录都要交到 `/app/output`。来源语义和版面需由执行者核对；程序校验负责发现缺文件、错误定位、内容变动及约束不匹配。
