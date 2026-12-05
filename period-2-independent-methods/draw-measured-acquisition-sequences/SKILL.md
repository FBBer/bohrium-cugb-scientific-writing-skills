---
name: draw-measured-acquisition-sequences
description: 将实验日志绘为可编辑的共同时钟时间图，逐行核对事件先决条件、测量区间和质控门。
---

# 原日志采集与复核时间图

先定位共同时钟、零点、单位与事件编号。将起止时长和瞬时质控点区分开，按原始记录检查每项先决条件。多条并行工作通道应有明确参与者或设备。

timeline.py 用 log.fields 绑定 id、role、kind、label、start、end、after。kind 支持 action、measurement、gate，after 用竖线表示多项先决条件。保留实验原始时钟，不以绘图顺序改写 start 与 end。

独立复算起止时间和组间对齐。检查质控点为菱形、区间条长与记录相符。把先决条件写错、构成环或让同一资源的时段重叠，应在生成前提出具体原因。

## 实际运行

先打开 /input/case.json、/input/task.md 和任务指定的真正原材料，核对 case_id、操作目标及输出合同。以下命令显示标准入口，均相对于本 Skill 的目录。先在工作目录制成一份原生稿，再检查实际导出件，按内容和版面修订一次。

~~~sh
python run.py inspect --input /input --work /app/work
python run.py build --input /input --work /app/work --out /app/output --plan /app/work/plan.json
python run.py check --input /input --work /app/work --out /app/output --plan /app/work/plan.json
~~~

根据本案材料写 plan.json，从本 Skill 的计划结构读字段。输入案型与附带的专用构图不同，可以直接在 /app/work 创建符合本案要求的可编辑原稿，并用 run.py finish 整理交付。每个事实用 至少一个真实源位置。长步骤先保存原生稿和证据，图像质量以实际出版文件为准。只使用输入中的数据和公开的必要说明。参赛固定案例的实际效果由平台运行确定。

离线执行 python example.py /tmp/teaching-case，演示读取真实示例资料并生成可编辑文件、PDF、PNG。METHOD.md 解释源定位与任何自定义输出合同。CHECKS.md 记录独立复查及可重现的数据。
