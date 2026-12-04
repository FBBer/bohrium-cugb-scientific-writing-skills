---
name: compose-study-summary
description: 从原始研究描述和观测制作可编辑图形摘要，串起研究问题、设计、实测结果和有条件的结论。
---

# 图形摘要

1. 读取当前任务的 `/input/task.md`、`/input/case.json`、实际原件及 `output_contract`，先定交付物、允许的改动及输出规格。运行 `python3 <SKILL目录>/run.py inspect`，在 `/app/work/inventory.json` 查看原文、表行、PDF 和原生文件结构。
2. 用读者需要知道的问题确定主标题。选可回到原文件的设计和主结果，图中保留必要的比较条件、单位和结果方向。如果论文只有定性证据，使用带原始锚点的关系图。 按 [METHOD.md](METHOD.md) 从当前输入写 `/app/work/plan.json`。
3. 运行 `python3 <SKILL目录>/run.py build`。打开实际 SVG 或 PPTX 与导出的 PDF、PNG，按页面或面板目检。在成图尺寸和缩略图两次读取。查数值、对照组、方向、定量来源和适用范围。来源表达不足时把结论停在观察层，缺项写进 uncertainty。
4. 根据页面复核修正计划并复跑。比较原始数据与 `source-ledger.json` 以及实际改动记录。用 `python3 <SKILL目录>/run.py finish` 完成任务。若 `contract-review.json` 列出原始合同差异，依据实际工作产物写入 `/app/work/fields.json`，用 `finish --fields /app/work/fields.json` 补齐当前案例特有字段。字段类型与原合同不同时，按合同整合实际交付的路径、位置和状态，再验证 JSON。材料缺失时说明对应对象、页或行与影响。

目标是实物、来源和交付合同一起成立。可编辑源、实渲染和可核验记录都要交到 `/app/output`。来源语义和版面需由执行者核对；程序校验负责发现缺文件、错误定位、内容变动及约束不匹配。
