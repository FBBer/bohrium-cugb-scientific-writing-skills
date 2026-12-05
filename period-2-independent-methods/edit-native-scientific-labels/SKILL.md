---
name: edit-native-scientific-labels
description: 编辑已有科研 SVG 的文字、线型和几何，保留原对象 ID、多文本段样式及未改对象，导出可复核稿。
---

# 原示意图定点修订

使用原 SVG 的现有对象和图层。先记录每个要改的对象 ID、旧值、新值和原始要求，选择一个邻近对象做保留对照。支持标签里的上标、下标或多个字体段。

revision.py 读取 original、entries 和 retain_ids。字段默认 text。每项 entries 使用 id、field、from、to、source，可只改一个属性或原字串。指定旧值必须唯一匹配。可在同一文件修改多个明确目标。

重新读取原图与新图实际 XML，检查未改矢量对象与变更账，分别在最终物理尺寸看改字、线宽和比例尺。只有位图来源时先定位对象与不确定区域，需要重画时保留位图并分层。

## 实际运行

先打开 /input/case.json、/input/task.md 和任务指定的真正原材料，核对 case_id、操作目标及输出合同。以下命令显示标准入口，均相对于本 Skill 的目录。先在工作目录制成一份原生稿，再检查实际导出件，按内容和版面修订一次。

~~~sh
python run.py inspect --input /input --work /app/work
python run.py build --input /input --work /app/work --out /app/output --plan /app/work/plan.json
python run.py check --input /input --work /app/work --out /app/output --plan /app/work/plan.json
~~~

根据本案材料写 plan.json，从本 Skill 的计划结构读字段。输入案型与附带的专用构图不同，可以直接在 /app/work 创建符合本案要求的可编辑原稿，并用 run.py finish 整理交付。每个事实用 至少一个真实源位置。长步骤先保存原生稿和证据，图像质量以实际出版文件为准。只使用输入中的数据和公开的必要说明。参赛固定案例的实际效果由平台运行确定。

离线执行 python example.py /tmp/teaching-case，演示读取真实示例资料并生成可编辑文件、PDF、PNG。METHOD.md 解释源定位与任何自定义输出合同。CHECKS.md 记录独立复查及可重现的数据。
