# 原件与操作

已有演示时指定 operation=edit 与 deck。每条 changes 需给 slide（物理页，从 1 开始）、shape_id、kind、source 和旧值。text 或 notes 用 old、new 精确指向同一段落中的连续字符。notes 选该页原讲者备注正文。重复文字可提供 paragraph（从 1 开始）。table_cell 接受 table_cell=[行,列]，原生表的行列均从 1 开始。
chart_cell 的 sheet、cell 指图表**嵌入的工作簿**。source 独立指向权威原材料的工作表、单元格或 CSV 行。省略 new 时直接使用来源的值。新数字只在原缓存、嵌入单元格和 old 三方一致时写入。它保留图表的序列定义、轴、版式及其他数据。需要更换类别名时也可绑定文本型单元格。公式驱动、外链或透视图需要先定位其实际数据源，再按原任务选用相应的 Office 工具。
box 可按原 old_emu 和 new_emu 修正对象坐标，单位为 EMU，1 磅等于 12700 EMU。文字超出框时，先读评语决定改写、移动还是拆页。独立修改尝试在工作目录完成，校验通过后生成 presentation.pptx。object-changes.json 列出实际变化的包部件和原样保留的部件数。
需要从材料新建时用 operation=compose，提供 template、layout、audience、seconds、slide_count 与 pages。每页填 title、claim、notes、seconds、sources，可带原论文裁图或可编辑原始表。

单序列实心竖柱可在 column_checks 指定 slide、shape_id、series=0 和六位十六进制填色 fill。检查会对照原生数值和导出 PDF 中每根柱子的方向、高度与零线。若负值沿用本序列颜色，可在 chart_cell 加 negative_fill=same_series。叠堆、多序列、渐变或自定义柱形需要分别按图核对。

## 原始证据与交付

source / sources 里的每项需要 file，并指定物理定位。PDF 可用 page 与 block（从 1 开始，以 inspect 给出的块序为准），可补 quote 检验原文片段。Excel 用 sheet 和 cell，CSV/TSV 用 row、field、可选 header。文本用 line，演示可用 slide 和 shape_id。evidence.json 中保留原件散列与定位。原合同有专门的返回结构时，把真实字段写到 plan.result，可嵌套 @case_id、@native、@status、@files、@evidence、@limits、@map、@pages。若合同是外部 JSON Schema，使用 --schema。若合同是文字，按其字段和类型写相应的校验规则。收到缺件时保留有证据的部分，在 limits 中逐条说明。
交付包含可重新编辑的 presentation.pptx、实渲 PDF、每页 PNG、来源、编辑计划与结构化结果。核对调用成功后，仍需按实际播放尺寸查看每页，特别留意裁边、字形、单位、表格行与讲稿内容。渲染条件缺失时，原生稿与部分完成状态一并保留。原任务要求的特殊格式或文件命名依 case.json 填写。
Python 3.10+。首次单独安装可执行 pip install -r requirements.txt。导出使用已有 LibreOffice 或 soffice 和本机中文字体，工作目录读写均在输入和交付所在设备。请使用当前运行环境的 resources.yaml 选择已配工具。


## 从零复现教学案例

    python example.py /tmp/new-slide-example

这份演示的原始材料由 teaching.py 在本地生成。正式任务读取组织方给出的原件。
