---
name: place-signed-compartment-edges
description: 绘制带区室和证据强度的生物相互作用图，保留关系方向、实体类别与可编辑符号。
---

# 区室与关系符号图

逐条读生物材料，记录实体名、类别、所在区室、方向和关系。引用原文原图位置。区分基因、蛋白、化合物、受体、作用与转运，不用一类箭头代替全部机制。

pathways.py 从 evidence 定位 compartments、nodes、edges 的原记录。位置只在外部计划中改变，不能随布局改写事实。节点 class 支持 gene/protein/receptor/metabolite/process/signal。边用 activation/inhibition/transport/binding/association/modification，来源支持 observed/interpreted/proposed 三种陈述强度。

检查抑制端横线、跨膜方向、结合圆环和反馈线是否清楚。原材料未给分子通路时能保留为观察结果，避免虚构中间节点。

## 实际运行

先打开 /input/case.json、/input/task.md 和任务指定的真正原材料，核对 case_id、操作目标及输出合同。以下命令显示标准入口，均相对于本 Skill 的目录。先在工作目录制成一份原生稿，再检查实际导出件，按内容和版面修订一次。

~~~sh
python run.py inspect --input /input --work /app/work
python run.py build --input /input --work /app/work --out /app/output --plan /app/work/plan.json
python run.py check --input /input --work /app/work --out /app/output --plan /app/work/plan.json
~~~

根据本案材料写 plan.json，从本 Skill 的计划结构读字段。输入案型与附带的专用构图不同，可以直接在 /app/work 创建符合本案要求的可编辑原稿，并用 run.py finish 整理交付。每个事实用 至少一个真实源位置。长步骤先保存原生稿和证据，图像质量以实际出版文件为准。只使用输入中的数据和公开的必要说明。参赛固定案例的实际效果由平台运行确定。

离线执行 python example.py /tmp/teaching-case，演示读取真实示例资料并生成可编辑文件、PDF、PNG。METHOD.md 解释源定位与任何自定义输出合同。CHECKS.md 记录独立复查及可重现的数据。
