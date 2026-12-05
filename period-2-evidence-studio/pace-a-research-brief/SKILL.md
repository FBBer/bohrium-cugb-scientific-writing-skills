---
name: pace-a-research-brief
description: Organize a timed academic research presentation for a named audience with page-level claims, transitions, evidence, spoken notes and a checked total duration.
---

# 学术汇报内容组织

从听众、时长和需要作出的判断反推结构。先用一句话给听众结论，再用最少的图表解释依据和局限。

1. 读取 /input/case.json 与实际 task.md。抄出 case_id、约束、输出路径和 output_contract 的每个键及类型。运行 python make.py inspect，打开 /app/work/inventory.json 中列出的原件；题名与文件名不能代替证据。
2. 为本案例写 /app/work/plan.json。budget_seconds、audience、page_count 与 pages 依据题面设置。每页明确 seconds、claim、body、source、notes，可附 transition、question、boundary。真实表格与图使用 visual，源页定位进入备注。exact_time 为真时会核验总和相等；题目给上限时只要求不超时。需改既有页级文字与讲稿可用 original 和 edits，顺序变更可在原文件中移动原生 slideId，并在新顺序逐页校读。 参见 METHOD.md 里的来源写法和原生文件交付方式。
3. 运行 python make.py build 再运行 python make.py check。每个命令从本技能目录启动，可用 --input、--out、--plan 指定其他路径。题面给定的文件名、格式、页数和单位具有优先权。
4. 从第一页口述到末页，核对开始和结束秒数、删减优先级、证据出现位置，以及结论后听众应做的事。不要把预计秒数写成真实排练结果。 修正发现的问题，再打开最终导出图核验。记录真实改动、来源、尚未确认的内容与文件名，原生 PPTX、渲染图和 result.json 一同放入 /app/output。

有既有素材时先编辑指定原件。若本例使用特殊结构、当前辅助程序不能完整处理，可直接用原生编辑工具实现并借助 casework.py finish 交付。尽早保存已完成的可编辑工作，按当前事实标记完成状态。预算按实际题面安排，优先保证核心产物可打开、可复核。

离线教学样例可以用 python example.py /tmp/new-example 在空目录重做。example/plan.json 展示可执行参数，CHECKS.md 记录独立材料上的本地检验。
