---
name: draw-a-scientific-section
description: Create and edit layered scientific schematics, annotated spatial sections, or source-linked process diagrams from scientific materials. Use for journal figures with physical positions, scale bars, callouts and original SVG edits.
---

# 科研示意图生成与编辑

先找出题目要求读者从图上判断的空间关系。保留模型、实测、推断三类信息，参照范围与观察方向逐一核对。

1. 读取 /input/case.json 与实际 task.md。抄出 case_id、约束、输出路径和 output_contract 的每个键及类型。运行 python make.py inspect，打开 /app/work/inventory.json 中列出的原件；题名与文件名不能代替证据。
2. 为本案例写 /app/work/plan.json。以给定边界和各层顶点为准。features 选 area、path、point 或 flow，每组使用原始坐标、稳定 id 及来源。callouts 的 target 和 at 指具体物体与原坐标。完整坐标数组可回查，每个比例尺可重算。抽象机制、跨面板布局或缺少坐标的概念图可以另行编辑 SVG，注明示意比例。 参见 METHOD.md 里的来源写法和原生文件交付方式。
3. 运行 python make.py build 再运行 python make.py check。每个命令从本技能目录启动，可用 --input、--out、--plan 指定其他路径。题面给定的文件名、格式、页数和单位具有优先权。
4. 把像素距离换回原坐标，逐个检查交点和指针，核实水平比例、垂直比例、方向和单位。逐个点选文字与层组，另开缩印图核对。 修正发现的问题，再打开最终导出图核验。记录真实改动、来源、尚未确认的内容与文件名，原生 SVG、渲染图和 result.json 一同放入 /app/output。

有既有素材时先编辑指定原件。若本例使用特殊结构、当前辅助程序不能完整处理，可直接用原生编辑工具实现并借助 casework.py finish 交付。尽早保存已完成的可编辑工作，按当前事实标记完成状态。预算按实际题面安排，优先保证核心产物可打开、可复核。

离线教学样例可以用 python example.py /tmp/new-example 在空目录重做。example/plan.json 展示可执行参数，CHECKS.md 记录独立材料上的本地检验。
