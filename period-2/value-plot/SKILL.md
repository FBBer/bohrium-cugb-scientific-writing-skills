---
name: value-plot
description: 从实际数据行绘制可核对的科研图表，修订系列、坐标或单位并保留重绘数据。
---

# 科研数据图表生成与编辑

查真实数据表、工作表名、表头行、单位与误差栏定义。先选观察单位，再决定横轴是连续数值还是有序类别。同一读数来自两个样本时分别保留；缺测留空，零和负数保留。编辑既有图时先找源表与原矢量，能重绘则保留原图与原始绘图参数并对照；只改标注用原 SVG 的定位编辑。把目标读数与图元抽查三处，尤其是相同值、不等间距、极端值和误差定义。

## 在本次材料上运行

1. 在 `/skills/weekly-skill` 执行 `python3 run.py inspect`，读取 `/input/case.json`、`/input/task.md`、`/app/work/inventory.json`。从原附件核对实际任务、交付字段、语言、尺寸、编辑范围与页数。原始证据片段在 `/app/work/sources.json`。扫描页、图像、合并单元格与复杂排版直接看原件。
2. 将本案例的科学判断写入 `/app/work/plan.json`。先写可独立复核的主体，再补必要条件、图面和备注。字段和可运行的小例子见 [接口与检查](METHOD.md) 与 [示例输入](example.json)。来源项用 file、loc、quote，loc 照抄索引中的定位。只能从图面读取时用 file、loc、region（归一化框）并实际打开所标位置。模型负责解释材料，脚本核对定位和实际文件。
3. 执行 `python3 run.py build`。打开 `/app/output` 的 PDF/PNG 看实际图面，PPT 每页至少看一次；回到原材料核对一个关键结论、图形端点或数据读数。修改结果再跑。查看 `visual-check.json`、`evidence.json` 及 `/app/work/contract-review.json` 的具体项。遇到缺项先保存当前可编辑成果，无法判定的原因写入计划的 uncertainty。
4. `result.json` 保留原 case_id 与 output_contract。案例特有字段手工按原件写入 `/app/work/fields.json`，运行 `python3 run.py finish --fields /app/work/fields.json`。修改材料或图稿后重新 build。如果指定文件名，可在计划 filenames 中将默认相对路径映射到目标相对路径。交付时列出实际文件与仍需核对的事项。
