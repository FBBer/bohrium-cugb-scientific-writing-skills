---
name: edit-evidence-in-powerpoint
description: Revise technical PowerPoint slides under a concrete review request. Update styled text, editable tables, native chart caches and embedded worksheet cells together while retaining untouched source slides, media and notes. Also compose new slides when the task supplies only original research materials.
---

# 学术 PPT 生成与编辑

打开实际起始稿、审阅意见及原始数据。记录需要修改的页、对象 ID、旧值与证据。科研图中的一个数常同时出现在段落、表格、图表缓存和嵌入的数据工作簿。分别核对这些位置，逐条写出本次授权的改动。chart_cell 会在保存前同时比对数据工作簿与所有引用同一单元格的缓存。text 支持跨格式文本段的替换。原件、修改记录及预览用于复查逐页差异。只有原论文、要求新建时，改用 compose。

在 /input/case.json 和 /input/task.md 读取原任务，优先使用材料中指定的论文、原稿、模板和输出合同。在技能目录运行：

    python workflow.py inspect --inventory /app/work/inventory.json
    python workflow.py build --plan /app/work/plan.json
    python workflow.py check

默认交付目录为 /app/output。输入与交付目录可分别用 --input、--out 指定。plan.json 由当次原材料形成，example.py 可在独立目录演示调用。返回给用户时先说明主要结果，再给原生文件、来源定位及仍需确认的内容。

详见 METHOD.md 的字段和异常处理，CHECKS.md 给出实际复测结果。

## 先完成审稿人点名的改动

读 task.md 后列出请求涉及的物理页和对象。用原生图表引用的工作簿公式定位单元格。改同一科学量时，对照原表、正文、备注与投影图。实心竖柱混有负数且标签挤在零线时，可为本次 chart_cell 指定 category_labels=below_plot。只有确实涉及修改范围时才调整轴标签。

先读 inspect 产生的 inventory.json，再根据本次任务编写 /app/work/plan.json。受众、总时间、幻灯片数量、模板名称及文件命名以题面为准。如果案例要求固定文件名，复制通过校验的成品到该名字，给结果字段填真实相对路径。运行 check 后按每页投影大小检查图、表、公式与页脚，再报告完成的内容、可编辑文件和出处。
