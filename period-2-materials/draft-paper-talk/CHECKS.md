# 本地实测

从两组原材料分别生成计划和成品，并重新打开原生文件与 PDF。每组的输入目录均未预置制作计划。

从原论文裁取图像。独立阅读者复核了累计排放份额与海洋碳汇的两个年代读数，并用可编辑表格在投影页呈现。

| 材料 | 可编辑件 | PDF 页数 | 核对项目 |
|---|---|---:|---|
| raw-paper-talk-1 | presentation.pptx | 2 | {"pdf_pages": 2, "seconds": [46, 54], "source_figures": ["Figure 1", "Figure 2"]} |
| raw-paper-talk-2 | presentation.pptx | 2 | {"pdf_pages": 2, "seconds": [33, 42], "source_figures": ["Figure 5", "Figure 6"]} |

旧有手工计划也完成构建。单独改写源文件后，构建与定稿均中止。已由人编辑的计划可保留。

可执行 `python3 raw_example.py NEW_FOLDER` 复跑另一个独立的教学例子，输出目录含可编辑成品、PDF 和定位信息。
