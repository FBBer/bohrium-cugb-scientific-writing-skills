---
name: read-academic-template
description: 学术 PPT 模板与格式适配。为模板迁移后的幻灯片生成朗读副本，按原表和页面标题导航。
---

# 学术 PPT 模板与格式适配

为模板迁移后的幻灯片生成朗读副本，按原表和页面标题导航。

在 reading_order.pages 限定可添加描述的页面。默认另存 reading-copy.svg 或 reading-copy.pptx；新建作品允许通过 primary 将描述写入主稿。reading.html 给出离线目录、原生数据表和逐项阅读顺序。对照输出和原稿，再决定如何交付阅读稿。

## 案例决策

将内容按真实母版、占位符和版式名映射。跨画幅时核对缩放、裁图和对齐，确认图表工作簿、页内关系和备注仍可编辑。

在真实案例中先运行 inspect，读取 /app/work/case-brief.json 及原材料。以结论、比较条件、数字或方向、原始坐标和产物路径组成交付说明。材料支持的范围写入结论，逐页或逐图复核实际渲染。

1. 在技能目录执行 `python3 run.py inspect`。读取本案的任务、原始材料与 output_contract，记录目标语言、图幅或页数、允许变更的对象、必须交付的文件名。
2. 以本案材料填写 work/plan.json，来源逐项写 file、loc、quote。按任务选择新建或在真实原稿上修改。需要单独的校样时才将相应 deliver 选项设为 true。example.json 给出了这一方法的可运行示例。
3. 执行 `python3 run.py build`，打开可编辑文件和导出页，至少复核一个关键结论、一处来源和一个指定图面条件。修正后使用 `python3 run.py finish` 复查契约。按原任务说明列出结论、重要证据、交付文件及适用范围。

[接口与运行示例](METHOD.md) · [独立复测记录](CHECKS.md) · [本题公开源码](https://github.com/FBBer/bohrium-cugb-scientific-writing-skills/tree/cugb-p2-five-methods-20261203/period-2-five-methods/reading-order/read-academic-template)
