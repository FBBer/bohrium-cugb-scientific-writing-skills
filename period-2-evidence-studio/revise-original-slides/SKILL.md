---
name: revise-original-slides
description: Revise or create editable academic PowerPoint slides with exact changes to original runs, tables, chart data and notes, and confirm unrelated source parts and original masters are preserved.
---

# 学术 PPT 生成与编辑

优先从实际原稿的页、图表、单元格和备注定位改动。把同一事实在标题、图表缓存、工作簿、表格及讲稿中的副本列齐。

1. 读取 /input/case.json 与实际 task.md。抄出 case_id、约束、输出路径和 output_contract 的每个键及类型。运行 python make.py inspect，打开 /app/work/inventory.json 中列出的原件；题名与文件名不能代替证据。
2. 为本案例写 /app/work/plan.json。original 指源 PPTX；edits 的 slide 从 1 开始，shape 用真实 id 或唯一名称。text/notes 使用 old、new，可跨格式片段。cell 使用一基行列；chart 使用原系列名和类目并同步 Excel 内嵌数据。对每一项指定纠正依据。要从科研材料生成新稿可改用 pages 模式，保留题定模板、可编辑对象和备注。组合图、外部工作簿或新型对象在原稿上直接编辑，留下逐对象差异。 参见 METHOD.md 里的来源写法和原生文件交付方式。
3. 运行 python make.py build 再运行 python make.py check。每个命令从本技能目录启动，可用 --input、--out、--plan 指定其他路径。题面给定的文件名、格式、页数和单位具有优先权。
4. 回读未要求修改的页和资源哈希，分别读出缓存中的数值与内嵌表，最后对照渲染看符号、负值柱、日期、单位与换行。模板和讲稿的需求同样属于交付内容。 修正发现的问题，再打开最终导出图核验。记录真实改动、来源、尚未确认的内容与文件名，原生 PPTX、渲染图和 result.json 一同放入 /app/output。

有既有素材时先编辑指定原件。若本例使用特殊结构、当前辅助程序不能完整处理，可直接用原生编辑工具实现并借助 casework.py finish 交付。尽早保存已完成的可编辑工作，按当前事实标记完成状态。预算按实际题面安排，优先保证核心产物可打开、可复核。

离线教学样例可以用 python example.py /tmp/new-example 在空目录重做。example/plan.json 展示可执行参数，CHECKS.md 记录独立材料上的本地检验。
