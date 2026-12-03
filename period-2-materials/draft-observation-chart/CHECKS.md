# 本地实测

从两组原材料分别生成计划和成品，并重新打开原生文件与 PDF。每组的输入目录均未预置制作计划。

Palmer Penguins 的 344 行原表有 342 个可画观测。三种形状和颜色对应物种，另一套数据核对配对差与缺配。

| 材料 | 可编辑件 | PDF 页数 | 核对项目 |
|---|---|---:|---|
| raw-data-chart-1 | figure.svg | 1 | {"pdf_pages": 1, "points": 342, "range": [2700.0, 6300.0], "missing": 2} |
| raw-data-chart-2 | figure.svg | 1 | {"pdf_pages": 1, "differences": [-1.0, 0.0, 3.0, null]} |

旧有手工计划也完成构建。单独改写源文件后，构建与定稿均中止。已由人编辑的计划可保留。

可执行 `python3 raw_example.py NEW_FOLDER` 复跑另一个独立的教学例子，输出目录含可编辑成品、PDF 和定位信息。
