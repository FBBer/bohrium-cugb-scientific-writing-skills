# 图形摘要的接口与检查

新建的计划以 `title, groups, nodes, edges` 为骨架。groups 项用 id、label、可选 color。nodes 项用 id、group、label、sources，可加 row 调整同组次序。edges 项用 from、to、type、sources，可加 id、label。类型可用 flow、sequence、activates、inhibits、binds、association、transfer、signal、feedback、evidence、inferred；间接作用可在保留原类型的同时设 certainty 为 indirect。legend 将本次实际使用的类型映成目标语言。width_mm 控制物理宽度，dpi 控制印刷预览，caption 保存材料条件。

修原图时，计划直接填写 starting_svg 和 edits。每个 edits 项用原元素 id；改文字填 old 和 text，改视觉属性填 attributes 对象。按唯一的原字串或原 ID 执行，多个同名对象先到 inventory.json 核实。运行产生 edit-log.json 及同一渲染器的逐页 comparison 记录；原始输入保留。

如果正文提供了趋势数据，inset 用 file、x、y、title、xlabel、ylabel 指向原始 CSV 数值列；空值在曲线上形成真实断点，inset-data-map.json 记录行号。

## 最小调用示例

在本 Skill 目录内，用一个新的可写目录运行下列示例。example.py 只生成标明为教学示例的材料；比赛运行读取本次实际附件。

```sh
D=$(mktemp -d)
python3 example.py "$D"
python3 run.py inspect --input "$D/input" --work "$D/work" --output "$D/output"
python3 run.py build --input "$D/input" --work "$D/work" --output "$D/output"
```

检查 `$D/output/result.json`、实际可编辑文件及对应的渲染预览。多次重画应指向同一版输入和计划。版本 1.0，使用 Python 3.9+。用镜像已有的 PyMuPDF、Pillow、lxml；示意图导出还需要 CairoSVG 与 Cairo 或 Inkscape，数据图使用 matplotlib 和 openpyxl（XLSX），演示稿使用 python-pptx 及 LibreOffice。可通过 fontconfig 查找本机包含目标文字的字体；推荐 Noto Sans CJK SC。渲染失败会留下可编辑稿、实际错误与 partial 状态。

## 复核与其他格式

先看缩略图判断阅读顺序，再放大核对标注与原材料；对编辑工作并看原件与成品。定位相同内容时必须补足页、行、表列、实验条件。示例使用可编辑 SVG 或原生 PPTX，PDF 是实际导出件，PNG 可用来查看结果。其他强制格式、复杂外部媒体或多面板构图按案例用原生工具补做，核对相对路径和真实内容。自行产生额外交付物时，可用 `python3 casework.py deliver -h` 查看如何把真实输出和自定义字段绑定到原契约。

原始材料没有提供的关系、数值、显著性和额外推论应列为待核。来源匹配和文件检查只验证对应证据与技术结构；最后要逐项判断该证据能否支撑图面或页级主张。

## 从原材料起稿

以数值横坐标和实际观测列生成实测范围与可编辑插图。给出 --x-unit 与 --unit。空读数让曲线出现缺口；要求关系叙事的案例可用 --edges 指定原关系表。

在技能目录运行 `python3 run.py draft --help`。原始输入默认在 /input，工作目录在 /app/work，交付在 /app/output。各阶段可指定 --input、--work，需要时用 --output（build、finish）和 --plan。同名已有计划会保留；--refresh 只替换未经编辑的自动初稿。需要和人工稿并存时给 --plan 一个新文件名。

```sh
python3 run.py draft --source temperature.csv --x time --y temperature --unit °C --x-unit min
```

## 新一轮复核

带原始数值序列的图形摘要让测量曲线作为主图。实测极值、原始行号和横坐标由原表计算。空值保留在 inset-data-map.json；两侧已有观测之间的缺测断开曲线。

## 含出处的成品

原始观测按同一采样单元成对比较时，使用 --graph paired 并指定标识列、条件列和两个条件。差值固定为第二条件减第一条件。主图包含原值、配对差和样本范围。原始缺配和未参与的条件行保留于 paired-data-map.json。

~~~sh
python3 run.py draft --source readings.tsv --graph paired --pair point --condition session --levels before after --y reading --unit mm
~~~

只有条件明确一致或研究设计规定同单位配对时才选这个模式。若原表一组有多行，先确认是否有重复测量或需要更细的样本标识。没有明确配对时可以沿用数值序列或带出处的关系图。

[用实际材料生成的预览](https://github.com/FBBer/bohrium-cugb-scientific-writing-skills/blob/cugb-p2-three-evidence-20261203/period-2-showcase/group-distribution-abstract.png)。运行 `python3 raw_example.py NEW_FOLDER` 可从随包教学材料复测。

## 本版材料

分组与读数采用不同原始列。四分位数使用排序点在线性插值，坐标为实测数据，纵向偏移用于分开相同位置的符号。group-data-map.json 保留全部读数和原表位置。

在新的路径执行 `python3 raw_example.py NEW_DIRECTORY` 可通过随包教学数据复跑。
