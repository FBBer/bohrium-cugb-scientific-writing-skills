---
name: proof-graphical-abstract
description: Graphical Abstract（图形摘要）。让图中的主要发现可直接跳回有出处的材料，再返回原图。
---

# Graphical Abstract（图形摘要）

让图中的主要发现可直接跳回有出处的材料，再返回原图。

在计划内填写 proof_links，每项指明 page、label、source.file 和 source.loc。标签有多处时补归一化 box；仅能从图像读取的区域明确写 visual 为 true。打开 linked-proof.pdf，点击可见文字下划线跳到已核对的原句，再点证据卡回到原页。deliver_proof 控制是否把校样放入交付目录。

## 案例决策

先确定材料支持的一条主要发现，让读者顺着问题、直接证据和结论阅读。插图用原始数据，标注单位和缺口，图注保留适用条件。

在真实案例中先运行 inspect，读取 /app/work/case-brief.json 及原材料。以结论、比较条件、数字或方向、原始坐标和产物路径组成交付说明。材料支持的范围写入结论，逐页或逐图复核实际渲染。

1. 在技能目录执行 `python3 run.py inspect`。读取本案的任务、原始材料与 output_contract，记录目标语言、图幅或页数、允许变更的对象、必须交付的文件名。
2. 以本案材料填写 work/plan.json，来源逐项写 file、loc、quote。按任务选择新建或在真实原稿上修改。需要单独的校样时才将相应 deliver 选项设为 true。example.json 给出了这一方法的可运行示例。
3. 执行 `python3 run.py build`，打开可编辑文件和导出页，至少复核一个关键结论、一处来源和一个指定图面条件。修正后使用 `python3 run.py finish` 复查契约。按原任务说明列出结论、重要证据、交付文件及适用范围。

[接口与运行示例](METHOD.md) · [独立复测记录](CHECKS.md) · [本题公开源码](https://github.com/FBBer/bohrium-cugb-scientific-writing-skills/tree/cugb-p2-five-methods-20261203/period-2-five-methods/linked-proof/proof-graphical-abstract)
