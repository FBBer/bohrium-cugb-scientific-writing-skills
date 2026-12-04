---
name: compose-a-paper-seminar
description: Compose a timed, editable academic seminar from a paper and its real slide template. Locate each claim, formula or figure on its physical source page and attach original evidence and speaker notes.
---

# 论文转学术 PPT

先锁定听众、时长与限定页数。读原论文中的问题、模型、证据及适用范围，然后写下希望听众在每页带走的一句话。让方法论文的公式解释实际计算，让实证论文的图表回答比较问题。用 inspect 给出的物理页与文本块定位每个论断。采用原公式或原图时，把裁切框与同页公式或图注绑定，核对下标、量纲、坐标、色标与必要图例。定量表优先从原始单元格写入可编辑表格。补全逐页讲稿、转场和可追溯的问答。

在 /input/case.json 和 /input/task.md 读取原任务，优先使用材料中指定的论文、原稿、模板和输出合同。在技能目录运行：

    python workflow.py inspect --inventory /app/work/inventory.json
    python workflow.py build --plan /app/work/plan.json
    python workflow.py check

默认交付目录为 /app/output。输入与交付目录可分别用 --input、--out 指定。plan.json 由当次原材料形成，example.py 可在独立目录演示调用。返回给用户时先说明主要结果，再给原生文件、来源定位及仍需确认的内容。

详见 METHOD.md 的字段和异常处理，CHECKS.md 给出实际复测结果。

## 从原文判断先讲什么

按原文回答研究问题、方法、关键证据和限制。写计划时给每页一个可讲的主张，优先放原图、原公式或可复算的表。每页承接前一页，并为结论保留充分但审慎的措辞。把时间分配、原件位置和必要图注写进 notes。

先读 inspect 产生的 inventory.json，再根据本次任务编写 /app/work/plan.json。受众、总时间、幻灯片数量、模板名称及文件命名以题面为准。如果案例要求固定文件名，复制通过校验的成品到该名字，给结果字段填真实相对路径。运行 check 后按每页投影大小检查图、表、公式与页脚，再报告完成的内容、可编辑文件和出处。
