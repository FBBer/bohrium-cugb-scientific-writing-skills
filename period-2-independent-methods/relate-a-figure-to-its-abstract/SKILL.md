---
name: relate-a-figure-to-its-abstract
description: 从真实 PDF 或原图提取保真的证据区域，用可编辑标注生成图形摘要，并绑定图号、图注和结论范围。
---

# 保真提取原图并逐步解释

先在目标论文定位能回答主要问题的图。核实 PDF 物理页码、坐标、标尺、颜色及完整图注。仅定位原图的子范围时确认没有裁掉所需对照、单位或图例。

panelstory.py 的 figure.region 指定原 PDF 物理页和 box，或原图的 pixels。caption_source 绑定原图注，跨页图注要写可核查的 cross_page_figure_id。保留原裁片与可编辑说明分组，不能往位图重画后冒充原图。

在实际目标宽度打开 SVG、PDF 和 PNG。检查图与叙述顺序能否独立阅读，检查裁片及图注来自同一图号，获取用户材料的字体及版权要求。

## 实际运行

先打开 /input/case.json、/input/task.md 和任务指定的真正原材料，核对 case_id、操作目标及输出合同。以下命令显示标准入口，均相对于本 Skill 的目录。先在工作目录制成一份原生稿，再检查实际导出件，按内容和版面修订一次。

~~~sh
python run.py inspect --input /input --work /app/work
python run.py build --input /input --work /app/work --out /app/output --plan /app/work/plan.json
python run.py check --input /input --work /app/work --out /app/output --plan /app/work/plan.json
~~~

根据本案材料写 plan.json，从本 Skill 的计划结构读字段。输入案型与附带的专用构图不同，可以直接在 /app/work 创建符合本案要求的可编辑原稿，并用 run.py finish 整理交付。每个事实用 至少一个真实源位置。长步骤先保存原生稿和证据，图像质量以实际出版文件为准。只使用输入中的数据和公开的必要说明。参赛固定案例的实际效果由平台运行确定。

离线执行 python example.py /tmp/teaching-case，演示读取真实示例资料并生成可编辑文件、PDF、PNG。METHOD.md 解释源定位与任何自定义输出合同。CHECKS.md 记录独立复查及可重现的数据。
