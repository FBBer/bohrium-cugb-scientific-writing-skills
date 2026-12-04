---
name: present-paper-evidence
description: 把给定论文转成可编辑学术 PPT，按实际母版、页数、时长组织问题、方法、结果和局限，逐页绑定论文页码及图表。
---

# 论文转学术 PPT

1. 读取当前任务的 `/input/task.md`、`/input/case.json`、实际原件及 `output_contract`，先定交付物、允许的改动及输出规格。运行 `python3 <SKILL目录>/run.py inspect`，在 `/app/work/inventory.json` 查看原文、表行、PDF 和原生文件结构。
2. 通读实际论文，先用一句话确定主要贡献。建立每页主张、原始页锚、可用图表、讲述顺序和局限的表。原图从 PDF 的物理页面裁取，保留图中坐标和必要图例。原始表或数据用原生图表或表格。 按 [METHOD.md](METHOD.md) 从当前输入写 `/app/work/plan.json`。
3. 运行 `python3 <SKILL目录>/run.py build`。打开实际 SVG 或 PPTX 与导出的 PDF、PNG，按页面或面板目检。逐页核对版式、出处、讲稿和图表编号。检查表格、图表、标题和备注是否能在 PPTX 中单独编辑。图表，用原始编号和必要的单位。读完指定时长的全部讲稿。
4. 根据页面复核修正计划并复跑。比较原始数据与 `source-ledger.json` 以及实际改动记录。用 `python3 <SKILL目录>/run.py finish` 完成任务。若 `contract-review.json` 列出原始合同差异，依据实际工作产物写入 `/app/work/fields.json`，用 `finish --fields /app/work/fields.json` 补齐当前案例特有字段。字段类型与原合同不同时，按合同整合实际交付的路径、位置和状态，再验证 JSON。材料缺失时说明对应对象、页或行与影响。

目标是实物、来源和交付合同一起成立。可编辑源、实渲染和可核验记录都要交到 `/app/output`。来源语义和版面需由执行者核对；程序校验负责发现缺文件、错误定位、内容变动及约束不匹配。
