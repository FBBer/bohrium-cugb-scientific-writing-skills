# 本地实测

从两组原材料分别生成计划和成品，并重新打开原生文件与 PDF。每组的输入目录均未预置制作计划。

两处同名温度探头分别标为 east 和 west。关系清单标出每个端点与方向的原行。

| 材料 | 可编辑件 | PDF 页数 | 核对项目 |
|---|---|---:|---|
| raw-schematic-1 | figure.svg | 1 | {"pdf_pages": 1, "source_relations": 4, "entities": 5} |
| raw-schematic-2 | figure.svg | 1 | {"pdf_pages": 1, "source_relations": 3, "entities": 4} |

旧有手工计划也完成构建。单独改写源文件后，构建与定稿均中止。已由人编辑的计划可保留。

可执行 `python3 raw_example.py NEW_FOLDER` 复跑另一个独立的教学例子，输出目录含可编辑成品、PDF 和定位信息。
