---
name: draw-instrument-channels
description: Build or edit laboratory apparatus schematics and technical routes with named instrument ports, medium-specific paths, directionality, acquisition channels and ordered reading steps.
---

# 实验装置与技术路线图

从记录中找出实际器件、端口、介质、测量位置、读出量及时间顺序。用装置视图解释连接，用技术路线解释操作。

1. 读取 /input/case.json 与实际 task.md。抄出 case_id、约束、输出路径和 output_contract 的每个键及类型。运行 python make.py inspect，打开 /app/work/inventory.json 中列出的原件；题名与文件名不能代替证据。
2. 为本案例写 /app/work/plan.json。components 的 rect 定位置，ports 声明 side、offset、type、direction。channels 的 from/to 为器件与端口名称，type 选 fluid、sample、optical、signal 或 mechanical。结构化原始接线表可逐端校验，支持 from/to/type 对象及五项原始接线记录。steps 写操作与可观察读数。复杂装置可用分区和实物轮廓直接绘成原生 SVG。 参见 METHOD.md 里的来源写法和原生文件交付方式。
3. 运行 python make.py build 再运行 python make.py check。每个命令从本技能目录启动，可用 --input、--out、--plan 指定其他路径。题面给定的文件名、格式、页数和单位具有优先权。
4. 沿每一种介质走一遍，再从显示器反向追到传感端。检查光路交点、分支、开启顺序、时间差、标定单位和箭头。每个步骤可由组 id 回查；读数必须取自同一次记录。 修正发现的问题，再打开最终导出图核验。记录真实改动、来源、尚未确认的内容与文件名，原生 SVG、渲染图和 result.json 一同放入 /app/output。

有既有素材时先编辑指定原件。若本例使用特殊结构、当前辅助程序不能完整处理，可直接用原生编辑工具实现并借助 casework.py finish 交付。尽早保存已完成的可编辑工作，按当前事实标记完成状态。预算按实际题面安排，优先保证核心产物可打开、可复核。

离线教学样例可以用 python example.py /tmp/new-example 在空目录重做。example/plan.json 展示可执行参数，CHECKS.md 记录独立材料上的本地检验。
