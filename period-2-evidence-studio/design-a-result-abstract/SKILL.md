---
name: design-a-result-abstract
description: Build or edit an evidence-led graphical abstract from a research question, method, primary result and interpretation limits using original quantitative observations or a cited paper figure.
---

# 图形摘要

用一句话写研究问题和主结果。选一张能回答这个问题的原图，或一组能回算结果的数据，在一个画面上交代对象、证据与适用范围。

1. 读取 /input/case.json 与实际 task.md。抄出 case_id、约束、输出路径和 output_contract 的每个键及类型。运行 python make.py inspect，打开 /app/work/inventory.json 中列出的原件；题名与文件名不能代替证据。
2. 为本案例写 /app/work/plan.json。数据型模板接收 data.group、data.y、groups、comparison=[参照组,目标组]，statistic 为 mean 或 median。显示个体、分母、中心标记和有方向的差值，同时留存未入选与缺失记录。原图模式用 figure.source 的 PDF 物理页和裁剪框或图像像素框，补全 figure.caption 和 question、finding、scope 三项（heading、text、source）。这保留原装置或微观图像，解读文字可单独编辑。 参见 METHOD.md 里的来源写法和原生文件交付方式。
3. 运行 python make.py build 再运行 python make.py check。每个命令从本技能目录启动，可用 --input、--out、--plan 指定其他路径。题面给定的文件名、格式、页数和单位具有优先权。
4. 复算符号、分母与精度；对照原图轴名、图注和组别。缩至目标宽度核验主结果可独立阅读，分布中的重合点可区分。显著性、机制和因果只在材料直接支持时使用。 修正发现的问题，再打开最终导出图核验。记录真实改动、来源、尚未确认的内容与文件名，原生 SVG、渲染图和 result.json 一同放入 /app/output。

有既有素材时先编辑指定原件。若本例使用特殊结构、当前辅助程序不能完整处理，可直接用原生编辑工具实现并借助 casework.py finish 交付。尽早保存已完成的可编辑工作，按当前事实标记完成状态。预算按实际题面安排，优先保证核心产物可打开、可复核。

离线教学样例可以用 python example.py /tmp/new-example 在空目录重做。example/plan.json 展示可执行参数，CHECKS.md 记录独立材料上的本地检验。
