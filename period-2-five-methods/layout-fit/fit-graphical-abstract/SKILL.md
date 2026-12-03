---
name: fit-graphical-abstract
description: Graphical Abstract（图形摘要）。在指定的单栏或横向画幅中保留全幅摘要与留白。
---

# Graphical Abstract（图形摘要）

在指定的单栏或横向画幅中保留全幅摘要与留白。

在 layout_fit 指定 SVG 的 size_mm、margin_mm，或用 frames 为 PPT 指定 page、id/name、box（x、y、宽、高）、preferred_pt、minimum_pt。程序保留原始内容，字号不足时报告具体页。已有原稿且只授权局部勘误时用 copy 为 true，检查派生副本。最后查看 layout-fit.json 的实际 PDF 读回结果。

## 案例决策

先确定材料支持的一条主要发现，让读者顺着问题、直接证据和结论阅读。插图用原始数据，标注单位和缺口，图注保留适用条件。

在真实案例中先运行 inspect，读取 /app/work/case-brief.json 及原材料。以结论、比较条件、数字或方向、原始坐标和产物路径组成交付说明。材料支持的范围写入结论，逐页或逐图复核实际渲染。

1. 在技能目录执行 `python3 run.py inspect`。读取本案的任务、原始材料与 output_contract，记录目标语言、图幅或页数、允许变更的对象、必须交付的文件名。
2. 以本案材料填写 work/plan.json，来源逐项写 file、loc、quote。按任务选择新建或在真实原稿上修改。需要单独的校样时才将相应 deliver 选项设为 true。example.json 给出了这一方法的可运行示例。
3. 执行 `python3 run.py build`，打开可编辑文件和导出页，至少复核一个关键结论、一处来源和一个指定图面条件。修正后使用 `python3 run.py finish` 复查契约。按原任务说明列出结论、重要证据、交付文件及适用范围。

[接口与运行示例](METHOD.md) · [独立复测记录](CHECKS.md) · [本题公开源码](https://github.com/FBBer/bohrium-cugb-scientific-writing-skills/tree/cugb-p2-five-methods-20261203/period-2-five-methods/layout-fit/fit-graphical-abstract)
