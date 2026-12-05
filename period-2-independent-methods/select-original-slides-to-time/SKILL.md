---
name: select-original-slides-to-time
description: 按听众和时长挑选原生学术 PPTX 页面，在保留图表、形状和原备注的前提下生成逐页可讲路线。
---

# 在时长约束下选取原幻灯片

先定义科学报告要让听众验证的问题和可以省略的细节。把原稿切成有作用的证据页，保留必讲主张、前提和限制，并按实际时间比较可行方案。

slidechoice.py 收取 original、cards、routes、route。每张证据页要给出确切物理页、original_title、role、order、seconds、evidence 和 remarks。路线根据 required_roles、required_pages、min_pages、max_pages、max_seconds 与听众相关度进行约束选择。

对照实际幻灯片核查每个保留页的图表、原备注和母版；计时和外部讲述标为计划。准备提问、答案与过渡。加做一次短讲与长讲，验证都包含必需证据和边界。

## 实际运行

先打开 /input/case.json、/input/task.md 和任务指定的真正原材料，核对 case_id、操作目标及输出合同。以下命令显示标准入口，均相对于本 Skill 的目录。先在工作目录制成一份原生稿，再检查实际导出件，按内容和版面修订一次。

~~~sh
python run.py inspect --input /input --work /app/work
python run.py build --input /input --work /app/work --out /app/output --plan /app/work/plan.json
python run.py check --input /input --work /app/work --out /app/output --plan /app/work/plan.json
~~~

根据本案材料写 plan.json，从本 Skill 的计划结构读字段。输入案型与附带的专用构图不同，可以直接在 /app/work 创建符合本案要求的可编辑原稿，并用 run.py finish 整理交付。每个事实用 至少一个真实源位置。长步骤先保存原生稿和证据，图像质量以实际出版文件为准。只使用输入中的数据和公开的必要说明。参赛固定案例的实际效果由平台运行确定。

离线执行 python example.py /tmp/teaching-case，演示读取真实示例资料并生成可编辑文件、PDF、PNG。METHOD.md 解释源定位与任何自定义输出合同。CHECKS.md 记录独立复查及可重现的数据。
