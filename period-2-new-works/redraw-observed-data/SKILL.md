---
name: redraw-observed-data
description: 从 CSV、TSV 或 XLSX 原始观测复现可编辑科研图表，按指定单位、误差与分组核对每个数据图元，也可局部修改原 SVG。
---

# 科研数据图表

1. 读取当前任务的 `/input/task.md`、`/input/case.json`、实际原件及 `output_contract`，先定交付物、允许的改动及输出规格。运行 `python3 <SKILL目录>/run.py inspect`，在 `/app/work/inventory.json` 查看原文、表行、PDF 和原生文件结构。
2. 先判断数据是观测值、汇总值还是配对值。原有表头、分组、单位和误差类型保留来源位置。配对用同一标识及定义好的比较顺序。横坐标数值与分类的含义从任务确定。每一条缺测都保留行号。 按 [METHOD.md](METHOD.md) 从当前输入写 `/app/work/plan.json`。
3. 运行 `python3 <SKILL目录>/run.py build`。打开实际 SVG 或 PPTX 与导出的 PDF、PNG，按页面或面板目检。比对首尾和极值。逐组核对零值、缺测、正负号、误差条和标注。改图时先确定是否涉及数值的改变。只有改字、字号、颜色等局部变更时，才使用原 SVG 对象编辑入口。
4. 根据页面复核修正计划并复跑。比较原始数据与 `source-ledger.json` 以及实际改动记录。用 `python3 <SKILL目录>/run.py finish` 完成任务。若 `contract-review.json` 列出原始合同差异，依据实际工作产物写入 `/app/work/fields.json`，用 `finish --fields /app/work/fields.json` 补齐当前案例特有字段。字段类型与原合同不同时，按合同整合实际交付的路径、位置和状态，再验证 JSON。材料缺失时说明对应对象、页或行与影响。

目标是实物、来源和交付合同一起成立。可编辑源、实渲染和可核验记录都要交到 `/app/output`。来源语义和版面需由执行者核对；程序校验负责发现缺文件、错误定位、内容变动及约束不匹配。
