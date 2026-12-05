---
name: tell-a-measured-contrast
description: 以两个可比条件的实证对比为图形摘要焦点，记录真实来源、原条件数、差值与结论边界。
---

# 用实际对比结果领读

先选择原稿真正支持的研究问题和主结果。只保留足以回答问题的主要对比，确保量纲、样本构成和条件相容。在需要时给出实际变化大小及范围。

keyresult.py 从 comparison.values 的两个原始定位读数，比对 label_source 到实际行；同表跨行会报错。相对变化只在有可解释、非零基准且材料要求时出现。利用 question、method 和 boundary 划定听众能从主图读出的内容。

请从共同坐标轴反算两个读数并做减法。标题和图内一句结论限制到本样本。用原手稿支持每处数值与单位，区分历史记录、观察性对比和干预效应。

## 实际运行

先打开 /input/case.json、/input/task.md 和任务指定的真正原材料，核对 case_id、操作目标及输出合同。以下命令显示标准入口，均相对于本 Skill 的目录。先在工作目录制成一份原生稿，再检查实际导出件，按内容和版面修订一次。

~~~sh
python run.py inspect --input /input --work /app/work
python run.py build --input /input --work /app/work --out /app/output --plan /app/work/plan.json
python run.py check --input /input --work /app/work --out /app/output --plan /app/work/plan.json
~~~

根据本案材料写 plan.json，从本 Skill 的计划结构读字段。输入案型与附带的专用构图不同，可以直接在 /app/work 创建符合本案要求的可编辑原稿，并用 run.py finish 整理交付。每个事实用 至少一个真实源位置。长步骤先保存原生稿和证据，图像质量以实际出版文件为准。只使用输入中的数据和公开的必要说明。参赛固定案例的实际效果由平台运行确定。

离线执行 python example.py /tmp/teaching-case，演示读取真实示例资料并生成可编辑文件、PDF、PNG。METHOD.md 解释源定位与任何自定义输出合同。CHECKS.md 记录独立复查及可重现的数据。
