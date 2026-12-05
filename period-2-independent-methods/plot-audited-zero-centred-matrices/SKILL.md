---
name: plot-audited-zero-centred-matrices
description: 将带符号的原始测量映射进可编辑科学热图，保留实测零、微小非零、缺测和无记录格。
---

# 零值与缺测矩阵

先核实行与列的真实维度，包括月份、处理和基准。选择同量纲、共同零点的数据做发散色标，标出色标数值与单位。缺测与实际为零的观测使用不同标记，行列顺序需保持原材料要求。

matrix.py 读取 table 的 fields.row/column/value、原材料的 source_units，及 rows、columns。complete 指定是否要求全表。缺值编码可在 table.missing 配置；abs_scale 可设定范围，程序拒绝悄悄裁掉极值。每格均保留真实值、源行和状态。

随机挑正、负、零和缺测格回到源表。检查小数格式不会把微小非零误读成 0。导出后确认色标对称、文字仍可修改、低亮度端和白底 NA 有足够辨识度。

## 实际运行

先打开 /input/case.json、/input/task.md 和任务指定的真正原材料，核对 case_id、操作目标及输出合同。以下命令显示标准入口，均相对于本 Skill 的目录。先在工作目录制成一份原生稿，再检查实际导出件，按内容和版面修订一次。

~~~sh
python run.py inspect --input /input --work /app/work
python run.py build --input /input --work /app/work --out /app/output --plan /app/work/plan.json
python run.py check --input /input --work /app/work --out /app/output --plan /app/work/plan.json
~~~

根据本案材料写 plan.json，从本 Skill 的计划结构读字段。输入案型与附带的专用构图不同，可以直接在 /app/work 创建符合本案要求的可编辑原稿，并用 run.py finish 整理交付。每个事实用 至少一个真实源位置。长步骤先保存原生稿和证据，图像质量以实际出版文件为准。只使用输入中的数据和公开的必要说明。参赛固定案例的实际效果由平台运行确定。

离线执行 python example.py /tmp/teaching-case，演示读取真实示例资料并生成可编辑文件、PDF、PNG。METHOD.md 解释源定位与任何自定义输出合同。CHECKS.md 记录独立复查及可重现的数据。
