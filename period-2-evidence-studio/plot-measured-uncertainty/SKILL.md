---
name: plot-measured-uncertainty
description: Generate or edit publication plots and editable scientific charts from measured tables, including physical-row traceability, asymmetric intervals, missing observations and logarithmic scales.
---

# 科研数据图表生成与编辑

先明确观察单位、分组、重复层级、误差线定义和比较基准。读出每列真实单位、表头所在行和缺失策略。

1. 读取 /input/case.json 与实际 task.md。抄出 case_id、约束、输出路径和 output_contract 的每个键及类型。运行 python make.py inspect，打开 /app/work/inventory.json 中列出的原件；题名与文件名不能代替证据。
2. 为本案例写 /app/work/plan.json。data.file 指 CSV、TSV 或 XLSX；按原表头指定 x、y、group、lo、hi，以及 sheet、header、rows。误差棒列为绝对上下端点；若原表是标准差或标准误，先从原表逐行计算端点、另存计算记录，再作图。y_scale 支持 linear 和 log10，x_range、y_range 与 ticks 按原尺度填写。connect 依原记录顺序且在缺测处断开。组合图、分类分布、配对个体、混合模型或其他变换可直接编写原生图，保留受试者编号、估计量与统计方法。 参见 METHOD.md 里的来源写法和原生文件交付方式。
3. 运行 python make.py build 再运行 python make.py check。每个命令从本技能目录启动，可用 --input、--out、--plan 指定其他路径。题面给定的文件名、格式、页数和单位具有优先权。
4. 从最终 SVG 各抽取一个最小值、零值、最大值和区间端点，按坐标反算。检查图例、缺失处与原表行号，并在实际导出中辨认 °、μ、负号。 修正发现的问题，再打开最终导出图核验。记录真实改动、来源、尚未确认的内容与文件名，原生 SVG、渲染图和 result.json 一同放入 /app/output。

有既有素材时先编辑指定原件。若本例使用特殊结构、当前辅助程序不能完整处理，可直接用原生编辑工具实现并借助 casework.py finish 交付。尽早保存已完成的可编辑工作，按当前事实标记完成状态。预算按实际题面安排，优先保证核心产物可打开、可复核。

离线教学样例可以用 python example.py /tmp/new-example 在空目录重做。example/plan.json 展示可执行参数，CHECKS.md 记录独立材料上的本地检验。
