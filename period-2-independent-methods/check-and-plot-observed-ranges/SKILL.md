---
name: check-and-plot-observed-ranges
description: 绘制原始观测与报告区间的可编辑图，核对每组读数、覆盖范围、观测量纲及 n，支持科学绘图和图表复核。
---

# 样本与报告区间同轴图

明确每条区间的含义。来源只给样本最小值与最大值时按实际范围标注。来源报告 SE、SD、CI 或分位点时按原定义展示，提交前独立反算一个端点。缺测或重复观测需要显式处理。

intervals.py 读取 intervals.file 和 fields 中的 key/low/value/high/n。raw.fields 可给出 key/id/value。verify_mean 和 verify_range 按原材料声明启用，不能把所有区间都当成样本范围。若原材料给出数值参考线，用 reference_source 定位其值。

比较坐标上实际的端点、估计值、参考值与 n，挑一组重算。无法复算时区分报告给定与自己推导。不对缺失组绘制虚假零，只有真实零显示其数值。

## 实际运行

先打开 /input/case.json、/input/task.md 和任务指定的真正原材料，核对 case_id、操作目标及输出合同。以下命令显示标准入口，均相对于本 Skill 的目录。先在工作目录制成一份原生稿，再检查实际导出件，按内容和版面修订一次。

~~~sh
python run.py inspect --input /input --work /app/work
python run.py build --input /input --work /app/work --out /app/output --plan /app/work/plan.json
python run.py check --input /input --work /app/work --out /app/output --plan /app/work/plan.json
~~~

根据本案材料写 plan.json，从本 Skill 的计划结构读字段。输入案型与附带的专用构图不同，可以直接在 /app/work 创建符合本案要求的可编辑原稿，并用 run.py finish 整理交付。每个事实用 至少一个真实源位置。长步骤先保存原生稿和证据，图像质量以实际出版文件为准。只使用输入中的数据和公开的必要说明。参赛固定案例的实际效果由平台运行确定。

离线执行 python example.py /tmp/teaching-case，演示读取真实示例资料并生成可编辑文件、PDF、PNG。METHOD.md 解释源定位与任何自定义输出合同。CHECKS.md 记录独立复查及可重现的数据。
