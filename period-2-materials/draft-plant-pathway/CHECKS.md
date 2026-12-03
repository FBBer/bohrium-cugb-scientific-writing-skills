# 本地实测

从两组原材料分别生成计划和成品，并重新打开原生文件与 PDF。每组的输入目录均未预置制作计划。

教学观察按取样位置与指标分区。非因果的相关关系以没有箭头的虚线表示，页脚写明适用时段。

| 材料 | 可编辑件 | PDF 页数 | 核对项目 |
|---|---|---:|---|
| raw-plant-pathway-1 | figure.svg | 1 | {"pdf_pages": 1, "source_relations": 2, "entities": 3} |
| raw-plant-pathway-2 | figure.svg | 1 | {"pdf_pages": 1, "source_relations": 3, "entities": 4} |

旧有手工计划也完成构建。单独改写源文件后，构建与定稿均中止。已由人编辑的计划可保留。

可执行 `python3 raw_example.py NEW_FOLDER` 复跑另一个独立的教学例子，输出目录含可编辑成品、PDF 和定位信息。
