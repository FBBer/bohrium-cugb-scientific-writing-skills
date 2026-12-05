---
name: compare-conditional-evidence
description: 并排组织处理条件、观察结果及机制证据，使生物比较图保留对照、缺测与解释边界。
---

# 不同条件的证据对照

先列出实验条件再放进各自状态。对照组与处理组保持相同检查点，按原记录区分直接测量、描述、解释和未测。没有条件或关键证据的地方在图中保留空位并解释。

conditions.py 读取 observations 表的 condition/checkpoint/observed/level 列。compared_conditions 与 checks 给出实际条件和对应检查点。需要补充原图或描述时，使用 support_locators 链接到物理源文件位置。scope 用来给出结论范围。

逐格核回日期、对象、测量单位、对照与处理。把一个观察改成无对应测量的解释应能看出来。不能把材料列出的所有名词连接成因果通路。

## 实际运行

先打开 /input/case.json、/input/task.md 和任务指定的真正原材料，核对 case_id、操作目标及输出合同。以下命令显示标准入口，均相对于本 Skill 的目录。先在工作目录制成一份原生稿，再检查实际导出件，按内容和版面修订一次。

~~~sh
python run.py inspect --input /input --work /app/work
python run.py build --input /input --work /app/work --out /app/output --plan /app/work/plan.json
python run.py check --input /input --work /app/work --out /app/output --plan /app/work/plan.json
~~~

根据本案材料写 plan.json，从本 Skill 的计划结构读字段。输入案型与附带的专用构图不同，可以直接在 /app/work 创建符合本案要求的可编辑原稿，并用 run.py finish 整理交付。每个事实用 至少一个真实源位置。长步骤先保存原生稿和证据，图像质量以实际出版文件为准。只使用输入中的数据和公开的必要说明。参赛固定案例的实际效果由平台运行确定。

离线执行 python example.py /tmp/teaching-case，演示读取真实示例资料并生成可编辑文件、PDF、PNG。METHOD.md 解释源定位与任何自定义输出合同。CHECKS.md 记录独立复查及可重现的数据。
