# 本地实测

从两组原材料分别生成计划和成品，并重新打开原生文件与 PDF。每组的输入目录均未预置制作计划。

水箱、泵和仪表采用不同符号。装置图注明输送、回流和信号，把记录所列步骤排在图下。

| 材料 | 可编辑件 | PDF 页数 | 核对项目 |
|---|---|---:|---|
| raw-instrument-1 | figure.svg | 1 | {"pdf_pages": 1, "source_relations": 4, "entities": 4, "physical_mm": [170.0, 108.0]} |
| raw-instrument-2 | figure.svg | 1 | {"pdf_pages": 1, "source_relations": 4, "entities": 4, "physical_mm": [170.0, 108.0]} |

旧有手工计划也完成构建。单独改写源文件后，构建与定稿均中止。已由人编辑的计划可保留。

可执行 `python3 raw_example.py NEW_FOLDER` 复跑另一个独立的教学例子，输出目录含可编辑成品、PDF 和定位信息。
