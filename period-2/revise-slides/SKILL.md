---
name: revise-slides
description: 按明确修改指令生成或局部修订既有 PPTX，保留未涉及页面、备注、图表和可编辑对象。
---

# 学术 PPT 生成与编辑

先区分新建或修改。对原稿列出页码、对象名与原文，再指定变更；不要重建未涉及页面。复核关联的图注、备注和数字。

阅读原始案例与附件。将指定的可编辑文件、预览、来源和结果写到案例要求的位置。

## 读取材料

在 /skills/weekly-skill 运行 `python3 run.py inspect`，打开 /input/task.md、/input/case.json 和列出的真实附件。/app/work/sources.json 按物理页、原段、表行或 JSON 指针保存文本。/app/work/inventory.json 列出文件指纹、SVG 对象 ID、PPT 的真实版式和形状编号。图片或扫描页需要可视核对。任务文字或文件名不能作为科研结论的出处。

先按案例的语言写下一句给读者的结论，再写与该结论相对应的原文位置和限制。优先完成主交付件；索引只用来定位材料。
