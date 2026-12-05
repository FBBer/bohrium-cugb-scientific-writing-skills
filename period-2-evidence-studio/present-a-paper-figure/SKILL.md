---
name: present-a-paper-figure
description: Turn a research paper into an editable academic PowerPoint with verified paper figures, physical page and caption citations, original template layouts and speaker notes.
---

# 论文转学术 PPT

从论文做一张页级映射，串起问题、方法、核心结果、限制。先看 PDF 正文、图、图注与模板实页，再决定页数。

1. 读取 /input/case.json 与实际 task.md。抄出 case_id、约束、输出路径和 output_contract 的每个键及类型。运行 python make.py inspect，打开 /app/work/inventory.json 中列出的原件；题名与文件名不能代替证据。
2. 为本案例写 /app/work/plan.json。pages 各有 claim、source、body、notes 和真实 layout 名称或 [master,layout]。visual.kind 为 paper-figure 时，用物理页和完整坐标裁出原图，并另列 caption_source。table 可用原单元格作为可编辑表值。无图页可以在 details 放少量独立证据：value、label、rect、source。在备注中说明怎么读图和不能推到哪里。若论文是扫描件，用原页定位，肉眼读取；复杂公式另做原生对象。 参见 METHOD.md 里的来源写法和原生文件交付方式。
3. 运行 python make.py build 再运行 python make.py check。每个命令从本技能目录启动，可用 --input、--out、--plan 指定其他路径。题面给定的文件名、格式、页数和单位具有优先权。
4. 按原页检查标签、图号和每页的结论；同一图的结果与局限应能区分。打开 PPTX 检查母版和备注，核验 PDF 页数，逐页查看真实导出。 修正发现的问题，再打开最终导出图核验。记录真实改动、来源、尚未确认的内容与文件名，原生 PPTX、渲染图和 result.json 一同放入 /app/output。

有既有素材时先编辑指定原件。若本例使用特殊结构、当前辅助程序不能完整处理，可直接用原生编辑工具实现并借助 casework.py finish 交付。尽早保存已完成的可编辑工作，按当前事实标记完成状态。预算按实际题面安排，优先保证核心产物可打开、可复核。

离线教学样例可以用 python example.py /tmp/new-example 在空目录重做。example/plan.json 展示可执行参数，CHECKS.md 记录独立材料上的本地检验。
