# 本地实测

从两组原材料分别生成计划和成品，并重新打开原生文件与 PDF。每组的输入目录均未预置制作计划。

根据原始提纲分配 83 秒或 95 秒。在对应页加入原生测量表或差值图，保留可回查的原始数值。

| 材料 | 可编辑件 | PDF 页数 | 核对项目 |
|---|---|---:|---|
| raw-scientific-talk-1 | presentation.pptx | 3 | {"pdf_pages": 3, "seconds": [23, 27, 33]} |
| raw-scientific-talk-2 | presentation.pptx | 3 | {"pdf_pages": 3, "seconds": [27, 35, 33], "native_comparison": [4.0, 6.0, 5.0]} |

旧有手工计划也完成构建。单独改写源文件后，构建与定稿均中止。已由人编辑的计划可保留。

可执行 `python3 raw_example.py NEW_FOLDER` 复跑另一个独立的教学例子，输出目录含可编辑成品、PDF 和定位信息。
