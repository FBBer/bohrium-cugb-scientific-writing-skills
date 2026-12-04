---
name: fit-native-academic-layout
description: 用目标 PPTX 的实际母版和版式适配原始学术演示，保留原生文字、表格、图表工作簿和讲稿。
---

# PPT 模板适配

1. 读取当前任务的 `/input/task.md`、`/input/case.json`、实际原件及 `output_contract`，先定交付物、允许的改动及输出规格。运行 `python3 <SKILL目录>/run.py inspect`，在 `/app/work/inventory.json` 查看原文、表行、PDF 和原生文件结构。
2. 盘点原稿每页的标题、正文、原生图表、表格、备注及图片，再查看目标主题、版式名称、占位符、尺寸和装饰位置。为每一页点名目标版式。需要改变版心时注明每页真实可用区域。 按 [METHOD.md](METHOD.md) 从当前输入写 `/app/work/plan.json`。
3. 运行 `python3 <SKILL目录>/run.py build`。打开实际 SVG 或 PPTX 与导出的 PDF、PNG，按页面或面板目检。重新读回原生 PPTX，核对比例、完整页序、母版链接和可编辑对象。原始图表系列及工作簿和备注做包内对照。以渲染检查标题碰撞、内容截断、数据图可读性。
4. 根据页面复核修正计划并复跑。比较原始数据与 `source-ledger.json` 以及实际改动记录。用 `python3 <SKILL目录>/run.py finish` 完成任务。若 `contract-review.json` 列出原始合同差异，依据实际工作产物写入 `/app/work/fields.json`，用 `finish --fields /app/work/fields.json` 补齐当前案例特有字段。字段类型与原合同不同时，按合同整合实际交付的路径、位置和状态，再验证 JSON。材料缺失时说明对应对象、页或行与影响。

目标是实物、来源和交付合同一起成立。可编辑源、实渲染和可核验记录都要交到 `/app/output`。来源语义和版面需由执行者核对；程序校验负责发现缺文件、错误定位、内容变动及约束不匹配。
