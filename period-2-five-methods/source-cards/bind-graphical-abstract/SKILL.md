---
name: bind-graphical-abstract
description: Graphical Abstract（图形摘要）。把原始数据列的单位、面板名称和发现用原行绑定到摘要计划。
---

# Graphical Abstract（图形摘要）

把原始数据列的单位、面板名称和发现用原行绑定到摘要计划。

在计划中用 source_cards 声明 file、where、column 和 to（JSON Pointer）。定稿表每次只命中一行。字段可由原始 CSV、TSV 或 XLSX 的指定工作表提供；连续记录可用 columns 映射为对象数组。检查 work/resolved-plan.json 与 bound-source-cells.json。若案例需要字段对照，设置 deliver_cards 为 true。

## 案例决策

先确定材料支持的一条主要发现，让读者顺着问题、直接证据和结论阅读。插图用原始数据，标注单位和缺口，图注保留适用条件。

在真实案例中先运行 inspect，读取 /app/work/case-brief.json 及原材料。以结论、比较条件、数字或方向、原始坐标和产物路径组成交付说明。材料支持的范围写入结论，逐页或逐图复核实际渲染。

1. 在技能目录执行 `python3 run.py inspect`。读取本案的任务、原始材料与 output_contract，记录目标语言、图幅或页数、允许变更的对象、必须交付的文件名。
2. 以本案材料填写 work/plan.json，来源逐项写 file、loc、quote。按任务选择新建或在真实原稿上修改。需要单独的校样时才将相应 deliver 选项设为 true。example.json 给出了这一方法的可运行示例。
3. 执行 `python3 run.py build`，打开可编辑文件和导出页，至少复核一个关键结论、一处来源和一个指定图面条件。修正后使用 `python3 run.py finish` 复查契约。按原任务说明列出结论、重要证据、交付文件及适用范围。

[接口与运行示例](METHOD.md) · [独立复测记录](CHECKS.md) · [本题公开源码](https://github.com/FBBer/bohrium-cugb-scientific-writing-skills/tree/cugb-p2-five-methods-20261203/period-2-five-methods/source-cards/bind-graphical-abstract)
