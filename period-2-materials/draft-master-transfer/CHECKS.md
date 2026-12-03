# 本地实测

从两组原材料分别生成计划和成品，并重新打开原生文件与 PDF。每组的输入目录均未预置制作计划。

两个不同宽高比的母版适配案例都保留了原生图表、表格与备注，并重新打开检查。

| 材料 | 可编辑件 | PDF 页数 | 核对项目 |
|---|---|---:|---|
| raw-academic-template-1 | presentation.pptx | 2 | {"pdf_pages": 2, "native_charts": 1, "slide_layouts": ["Title Only", "Title Only"]} |
| raw-academic-template-2 | presentation.pptx | 3 | {"pdf_pages": 3, "native_charts": 1, "slide_layouts": ["Title Only", "Title Only", "Title Only"]} |

旧有手工计划也完成构建。单独改写源文件后，构建与定稿均中止。已由人编辑的计划可保留。

可执行 `python3 raw_example.py NEW_FOLDER` 复跑另一个独立的教学例子，输出目录含可编辑成品、PDF 和定位信息。
