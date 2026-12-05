---
name: map-sample-origin-and-transfer
description: 从科学材料画分区关系图，核对包含、来源、转运和阻隔的端点，提供可编辑 SVG 与出版导出。
---

# 层位到样品的关系图

把原位置、样品与下游处理看成不同实体。先把类别、层位和实体对应关系从材料中逐条抄出，再决定分区和阅读顺序；位置关系与因果关系使用不同标记。

incidence.py 从 model 定位的 JSON 读取 sections、objects 和 relations。每个对象带 id、section、label、column，关系以 from、to、relation 绑定。转运为实心箭头，取样为空心箭头，已证实的阻隔为平端，对应为点线。空间层位始终保留。

先遮住图例读一遍每条箭头，确认来源层、下游和邻近无关对象。从对象边界扣回引线的归属，复查原图未要求变动的对象。

## 实际运行

先打开 /input/case.json、/input/task.md 和任务指定的真正原材料，核对 case_id、操作目标及输出合同。以下命令显示标准入口，均相对于本 Skill 的目录。先在工作目录制成一份原生稿，再检查实际导出件，按内容和版面修订一次。

~~~sh
python run.py inspect --input /input --work /app/work
python run.py build --input /input --work /app/work --out /app/output --plan /app/work/plan.json
python run.py check --input /input --work /app/work --out /app/output --plan /app/work/plan.json
~~~

根据本案材料写 plan.json，从本 Skill 的计划结构读字段。输入案型与附带的专用构图不同，可以直接在 /app/work 创建符合本案要求的可编辑原稿，并用 run.py finish 整理交付。每个事实用 至少一个真实源位置。长步骤先保存原生稿和证据，图像质量以实际出版文件为准。只使用输入中的数据和公开的必要说明。参赛固定案例的实际效果由平台运行确定。

离线执行 python example.py /tmp/teaching-case，演示读取真实示例资料并生成可编辑文件、PDF、PNG。METHOD.md 解释源定位与任何自定义输出合同。CHECKS.md 记录独立复查及可重现的数据。
