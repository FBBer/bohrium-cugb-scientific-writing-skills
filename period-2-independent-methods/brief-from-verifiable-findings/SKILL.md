---
name: brief-from-verifiable-findings
description: 从实际数据、源图和模板制作结果先行的学术汇报，交付可编辑 PPTX、证据页和带计时的讲者备注。
---

# 结果先行的可编辑汇报

先从听众和报告目标选出最关键的可验证主张。首屏给主要结果，随后按需要安排数据对照、方法线索和现场问答，保持图、结论和来源在一页可读。

resulttalk.py 从 briefing.pages 逐页生成主张与证据，支持可编辑图表、表和原 PDF 裁片。需要指定母版时给 template 和 layout 索引。自动识别原黑底实色；主题图像或特殊模板可用 contrast 明确 dark/light。位图裁片保留原来源；用表格数据构建的图形原生可编辑。

打开演示与 PDF，确认页面宽高、文本对比、原数据显示比例、讲者备注内容和总时长。来源存在临床、工程或其他事实边界时逐条读回原材料。

## 实际运行

先打开 /input/case.json、/input/task.md 和任务指定的真正原材料，核对 case_id、操作目标及输出合同。以下命令显示标准入口，均相对于本 Skill 的目录。先在工作目录制成一份原生稿，再检查实际导出件，按内容和版面修订一次。

~~~sh
python run.py inspect --input /input --work /app/work
python run.py build --input /input --work /app/work --out /app/output --plan /app/work/plan.json
python run.py check --input /input --work /app/work --out /app/output --plan /app/work/plan.json
~~~

根据本案材料写 plan.json，从本 Skill 的计划结构读字段。输入案型与附带的专用构图不同，可以直接在 /app/work 创建符合本案要求的可编辑原稿，并用 run.py finish 整理交付。每个事实用 至少一个真实源位置。长步骤先保存原生稿和证据，图像质量以实际出版文件为准。只使用输入中的数据和公开的必要说明。参赛固定案例的实际效果由平台运行确定。

离线执行 python example.py /tmp/teaching-case，演示读取真实示例资料并生成可编辑文件、PDF、PNG。METHOD.md 解释源定位与任何自定义输出合同。CHECKS.md 记录独立复查及可重现的数据。
