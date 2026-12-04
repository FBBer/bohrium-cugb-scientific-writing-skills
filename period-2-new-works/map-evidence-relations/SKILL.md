---
name: map-evidence-relations
description: 把科研原文、草稿或关系清单转成可编辑科研示意图，也可保留原 SVG 的图元和样式做局部编辑。适合验证包含、流程、反馈和证据关系。
---

# 科研示意图

1. 读取当前任务的 `/input/task.md`、`/input/case.json`、实际原件及 `output_contract`，先定交付物、允许的改动及输出规格。运行 `python3 <SKILL目录>/run.py inspect`，在 `/app/work/inventory.json` 查看原文、表行、PDF 和原生文件结构。
2. 把每个结点和连接同原文核对。先做一份关系清单，再定阅读方向。用容器承载上下位关系或区室，独立标记实际流程、并列、反馈和证据。逐条检查起点和终点，尤其注意证据相关和因果的区别。 按 [METHOD.md](METHOD.md) 从当前输入写 `/app/work/plan.json`。
3. 运行 `python3 <SKILL目录>/run.py build`。打开实际 SVG 或 PPTX 与导出的 PDF、PNG，按页面或面板目检。每级结构都有可编辑对象。核对跨列连接、箭头方向、边的含义、图例和出版尺寸。图中写明关系成立的条件。如果任务提供起始 SVG，列出确切 ID 和允许改动的属性。
4. 根据页面复核修正计划并复跑。比较原始数据与 `source-ledger.json` 以及实际改动记录。用 `python3 <SKILL目录>/run.py finish` 完成任务。若 `contract-review.json` 列出原始合同差异，依据实际工作产物写入 `/app/work/fields.json`，用 `finish --fields /app/work/fields.json` 补齐当前案例特有字段。字段类型与原合同不同时，按合同整合实际交付的路径、位置和状态，再验证 JSON。材料缺失时说明对应对象、页或行与影响。

目标是实物、来源和交付合同一起成立。可编辑源、实渲染和可核验记录都要交到 `/app/output`。来源语义和版面需由执行者核对；程序校验负责发现缺文件、错误定位、内容变动及约束不匹配。
