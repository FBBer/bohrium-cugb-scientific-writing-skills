# 本地实测

从两组原材料分别生成计划和成品，并重新打开原生文件与 PDF。每组的输入目录均未预置制作计划。

NOAA 毛纳罗亚观测覆盖 1959–2025 年，67 个年均值为 315.98 至 427.35 ppm。另一组记录的缺测在曲线上留出断点。

| 材料 | 可编辑件 | PDF 页数 | 核对项目 |
|---|---|---:|---|
| raw-graphical-abstract-1 | figure.svg | 1 | {"pdf_pages": 1, "points": 67, "range": [315.98, 427.35], "source_first_row": 45} |
| raw-graphical-abstract-2 | figure.svg | 1 | {"pdf_pages": 1, "points": 4, "range": [16, 24], "source_first_row": 2} |

旧有手工计划也完成构建。单独改写源文件后，构建与定稿均中止。已由人编辑的计划可保留。

可执行 `python3 raw_example.py NEW_FOLDER` 复跑另一个独立的教学例子，输出目录含可编辑成品、PDF 和定位信息。
