# 学术 PPT 生成与编辑的接口与检查

starting_deck 配 chart_edits。每项写 slide、name 或 shape_id、series、category、expect、value 和 sources。工具精确匹配系列和类别，依据真实数值公式定位内嵌工作表。已知原工作簿和缓存不同可另给 expect_workbook。多项修改按顺序应用。单一行或列的原生分类图可用；遇到外链、公式或复合范围，保留原件并说明限制。普通改字仍用 edits。实际受影响的 OPC 部件和单元格写入 edit-log.json，未改页通过相同渲染器做像素对照。

已定位的材料可以用 source-to-objects.json 反查所有受影响的图元或页面。

新建计划包含 template（有模板时）、slides、slide_count、duration_seconds、audience。每页用 title、body（段落数组）、sources、notes、seconds，可加 role、transition、qa、source_label 和 layout；layout 允许真实名称或 {master,index}（从 0 起）。picture 用 file，PDF 加 page（物理页从 1 起）、可选 clip_pt=[x0,y0,x1,y1]。table 用 rows；chart 从实际 CSV 用 file、category、series（宽表列名）、unit、kind（bar/line）生成带数据工作簿的原生图。box 是相对页面的 [左,上,宽,高]；body_box 可与图表错开。逐页来源、时间和可编辑产物见 slide-map.json、timing.json、speaker-notes.md。

修订原稿的计划用 starting_deck 和 edits，每项用 slide（从 1 起）、shape_id 或 name、old、text、sources。表格另加 cell=[行,列]（从 1 起）；备注可指定 target 为 notes。迁入模板用 starting_deck、template、layouts，逐页填真实布局，主文件与来源都可继续编辑；页级映射与原件摘要见 edit-log.json。需要先迁模板再改字时，将首次产生的演示稿作为第二步实际输入，保存两份修改记录。

## 最小调用示例

在本 Skill 目录内，用一个新的可写目录运行下列示例。example.py 只生成标明为教学示例的材料；比赛运行读取本次实际附件。

```sh
D=$(mktemp -d)
python3 example.py "$D"
python3 run.py inspect --input "$D/input" --work "$D/work" --output "$D/output"
python3 run.py build --input "$D/input" --work "$D/work" --output "$D/output"
```

检查 `$D/output/result.json`、实际可编辑文件及对应的渲染预览。多次重画应指向同一版输入和计划。版本 2.0，使用 Python 3.9+。用镜像已有的 PyMuPDF、Pillow、lxml；示意图导出还需要 CairoSVG 与 Cairo 或 Inkscape，数据图使用 matplotlib 和 openpyxl（XLSX），演示稿使用 python-pptx 及 LibreOffice。可通过 fontconfig 查找本机包含目标文字的字体；推荐 Noto Sans CJK SC。渲染失败会留下可编辑稿、实际错误与 partial 状态。

## 复核与其他格式

先看缩略图判断阅读顺序，再放大核对标注与原材料；对编辑工作并看原件与成品。定位相同内容时必须补足页、行、表列、实验条件。示例使用可编辑 SVG 或原生 PPTX，PDF 是实际导出件，PNG 可用来查看结果。其他强制格式、复杂外部媒体或多面板构图按案例用原生工具补做，核对相对路径和真实内容。自行产生额外交付物时，可用 `python3 casework.py deliver -h` 查看如何把真实输出和自定义字段绑定到原契约。

原始材料没有提供的关系、数值、显著性和额外推论应列为待核。来源匹配和文件检查只验证对应证据与技术结构；最后要逐项判断该证据能否支撑图面或页级主张。

修改涉及负值的原生柱图时，部分 LibreOffice 直接转 PDF 会把负柱画到零线上方。预览先用同一 LibreOffice 转到临时 ODP，再导出 PDF，对原稿与改稿使用同一路径。交付的 PPTX 仍保留原始图表、数值格式与工作簿。
