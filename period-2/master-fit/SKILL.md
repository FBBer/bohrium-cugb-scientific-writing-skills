---
name: master-fit
description: 把论文或既有演示稿迁入指定的真实 PPTX 母版和版式，校验占位符继承、源内容和导出差异。
---

# 学术 PPT 模板与格式适配

读实际模板中的母版、版式、画布和占位符索引。先映射原页的标题、图和表，再按真实目标版式重排；记录每页的例外。

阅读原始案例与附件。将指定的可编辑文件、预览、来源和结果写到案例要求的位置。

## 读取材料

在 /skills/weekly-skill 运行 `python3 run.py inspect`，打开 /input/task.md、/input/case.json 和列出的真实附件。/app/work/sources.json 按物理页、原段、表行或 JSON 指针保存文本。/app/work/inventory.json 列出文件指纹、SVG 对象 ID、PPT 的真实版式和形状编号。图片或扫描页需要可视核对。任务文字或文件名不能作为科研结论的出处。

先按案例的语言写下一句给读者的结论，再写与该结论相对应的原文位置和限制。优先完成主交付件；索引只用来定位材料。
