---
name: compare-observed-duration-routes
description: 从成对时间量的原始记录中形成可编辑摘要，分组呈现样本数、中位数、等待区间和结论范围。
---

# 按时间分组的结果摘要

从摘要的主要科学问题出发，按原本的时间顺序阅读实际记录。整图选取需要比较的时间区间，框内标出条件、结果和解释边界，保持符号、单位和样本数可从原材料回查。

abstract_routes.py 读取 data.fields.first/next 与 cohorts.threshold。按低于阈值、达到或超过阈值分组，纳入完整对，保留只有一段的原始行号。右侧在共同零点画中间 50% 与中位数，左侧给前一阶段中位数。

按原表重新算每组样本量、两分位点和两个中位数。原题若没有合适的自然分界，解释选择的阈值或使用实证分组。以来源明确的关联范围和实际条件描述图形摘要。

## 实际运行

先打开 /input/case.json、/input/task.md 和任务指定的真正原材料，核对 case_id、操作目标及输出合同。以下命令显示标准入口，均相对于本 Skill 的目录。先在工作目录制成一份原生稿，再检查实际导出件，按内容和版面修订一次。

~~~sh
python run.py inspect --input /input --work /app/work
python run.py build --input /input --work /app/work --out /app/output --plan /app/work/plan.json
python run.py check --input /input --work /app/work --out /app/output --plan /app/work/plan.json
~~~

根据本案材料写 plan.json，从本 Skill 的计划结构读字段。输入案型与附带的专用构图不同，可以直接在 /app/work 创建符合本案要求的可编辑原稿，并用 run.py finish 整理交付。每个事实用 至少一个真实源位置。长步骤先保存原生稿和证据，图像质量以实际出版文件为准。只使用输入中的数据和公开的必要说明。参赛固定案例的实际效果由平台运行确定。

离线执行 python example.py /tmp/teaching-case，演示读取真实示例资料并生成可编辑文件、PDF、PNG。METHOD.md 解释源定位与任何自定义输出合同。CHECKS.md 记录独立复查及可重现的数据。
