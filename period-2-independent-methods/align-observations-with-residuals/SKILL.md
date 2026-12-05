---
name: align-observations-with-residuals
description: 将实验观测与有来源的参照曲线、带符号残差画在共用横轴的可编辑图中。
---

# 原始读数与带符号残差

先确认实际观测、模型预测或校准参考及各自单位。把量级差异放在上图，下图独立反算偏差。线性差值与比值的对数有不同科学含义，按材料或任务选择。

residuals.py 通过 data.fields 读取 id/x/observed/reference，检查缺失、唯一原编号与正值要求。yscale 设为 log 时上图使用对数值位置及实际压力刻度。residual 设 log_ratio 时取 log₁₀(实测/参考)，默认取差。reference 字段应定位研究材料、报告模型或明确说明的可复算推导。

从上图各自的实际刻度反算一个观测和参照点，核对下图残差符号。对真实零、对数线性、缺测和顺序变化分别检查。检测位置与参考模型必须来自可追溯材料。

## 实际运行

先打开 /input/case.json、/input/task.md 和任务指定的真正原材料，核对 case_id、操作目标及输出合同。以下命令显示标准入口，均相对于本 Skill 的目录。先在工作目录制成一份原生稿，再检查实际导出件，按内容和版面修订一次。

~~~sh
python run.py inspect --input /input --work /app/work
python run.py build --input /input --work /app/work --out /app/output --plan /app/work/plan.json
python run.py check --input /input --work /app/work --out /app/output --plan /app/work/plan.json
~~~

根据本案材料写 plan.json，从本 Skill 的计划结构读字段。输入案型与附带的专用构图不同，可以直接在 /app/work 创建符合本案要求的可编辑原稿，并用 run.py finish 整理交付。每个事实用 至少一个真实源位置。长步骤先保存原生稿和证据，图像质量以实际出版文件为准。只使用输入中的数据和公开的必要说明。参赛固定案例的实际效果由平台运行确定。

离线执行 python example.py /tmp/teaching-case，演示读取真实示例资料并生成可编辑文件、PDF、PNG。METHOD.md 解释源定位与任何自定义输出合同。CHECKS.md 记录独立复查及可重现的数据。
