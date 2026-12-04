---
name: layout-apparatus-ports
description: 从科研装置资料或流程清单重建可编辑装置和技术路线图，核对接口、介质方向、信号、回流、步骤顺序及成品尺寸。
---

# 实验装置与技术路线图

1. 读取当前任务的 `/input/task.md`、`/input/case.json`、实际原件及 `output_contract`，先定交付物、允许的改动及输出规格。运行 `python3 <SKILL目录>/run.py inspect`，在 `/app/work/inventory.json` 查看原文、表行、PDF 和原生文件结构。
2. 装置单元、功能和连接器分别登记。按真实上游到下游排列，记录回流去向与信号来源。方法步骤从操作原文提取，并写出明确的序次。跳步与分支按原始协议对照校验。 按 [METHOD.md](METHOD.md) 从当前输入写 `/app/work/plan.json`。
3. 运行 `python3 <SKILL目录>/run.py build`。打开实际 SVG 或 PPTX 与导出的 PDF、PNG，按页面或面板目检。检查每根管路的两端、介质和箭头方向。单独读步骤区，并反查原文。全图、局部放大和印刷规格各按任务提供的要求完成。
4. 根据页面复核修正计划并复跑。比较原始数据与 `source-ledger.json` 以及实际改动记录。用 `python3 <SKILL目录>/run.py finish` 完成任务。若 `contract-review.json` 列出原始合同差异，依据实际工作产物写入 `/app/work/fields.json`，用 `finish --fields /app/work/fields.json` 补齐当前案例特有字段。字段类型与原合同不同时，按合同整合实际交付的路径、位置和状态，再验证 JSON。材料缺失时说明对应对象、页或行与影响。

目标是实物、来源和交付合同一起成立。可编辑源、实渲染和可核验记录都要交到 `/app/output`。来源语义和版面需由执行者核对；程序校验负责发现缺文件、错误定位、内容变动及约束不匹配。
