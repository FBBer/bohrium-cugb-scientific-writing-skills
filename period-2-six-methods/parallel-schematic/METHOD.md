# 科研示意图生成与编辑的接口与检查

新建仍用 groups、nodes、edges。每条边可以填写 label 作为图中可读的关系名。默认 figure.svg 同时包含网络和逐条定位表，network.svg 保留单独的网络。如果规定主画布只能有网络，使用 composition 设置为 network，逐边表另写 relationship-view.svg。parallel-schematic.json 记录行 ID 与实体。编辑已有 SVG 时，svg-object-diff.json 比较有稳定 ID 的子树。

已定位的材料可以用 source-to-objects.json 反查所有受影响的图元或页面。

新建的计划以 `title, groups, nodes, edges` 为骨架。groups 项用 id、label、可选 color。nodes 项用 id、group、label、sources，可加 row 调整同组次序。edges 项用 from、to、type、sources，可加 id、label。类型可用 flow、sequence、activates、inhibits、binds、association、transfer、signal、feedback、evidence、inferred；间接作用可在保留原类型的同时设 certainty 为 indirect。legend 将本次实际使用的类型映成目标语言。width_mm 控制物理宽度，dpi 控制印刷预览，caption 保存材料条件。

修原图时，计划直接填写 starting_svg 和 edits。每个 edits 项用原元素 id；改文字填 old 和 text，改视觉属性填 attributes 对象。按唯一的原字串或原 ID 执行，多个同名对象先到 inventory.json 核实。运行产生 edit-log.json 及同一渲染器的逐页 comparison 记录；原始输入保留。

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

## 从原材料起稿

起点、终点、关系可使用 from、to、relation 或中文表头。两端可分别指定 from_id、to_id、from_group、to_group。重名用不同稳定 ID。同一实体须保持分组一致。

在技能目录运行 `python3 run.py draft --help`。原始输入默认在 /input，工作目录在 /app/work，交付在 /app/output。各阶段可指定 --input、--work，需要时用 --output（build、finish）和 --plan。同名已有计划会保留；--refresh 只替换未经编辑的自动初稿。需要和人工稿并存时给 --plan 一个新文件名。

```sh
python3 run.py draft --source edges.tsv --title "热量采集与校正"
```

## 新一轮复核

自动计划默认启用折行，超过四个分区时把流程按行布置。每个分区标题单独换行，主图为 figure.svg，关系及原表定位为 relationship-view.svg。修改已有 SVG 时仍按起始稿限制操作。

## 含出处的成品

关系表可使用 contains 或“包含”。把父对象写在 from、子对象写在 to，用稳定的 from_id/to_id 区分实体。多层归属画成可编辑 SVG 嵌套对象，原文明确记录的流程、证据或信号才使用连线。若一个子对象有多个父对象或原表形成环，先回源核对路径和归属。

python3 run.py draft --source relationships.tsv

打开 figure.svg 和 figure.pdf，逐一核对嵌套、箭头端点与标签。containment-map.json、relationship-view.svg、source-to-objects.json 分别保留父子关系、原表位置与反向索引。已有 SVG 使用原来的局部编辑接口。

[用实际材料生成的预览](https://github.com/FBBer/bohrium-cugb-scientific-writing-skills/blob/cugb-p2-three-evidence-20261203/period-2-showcase/parallel-schematic.png)。运行 `python3 raw_example.py NEW_FOLDER` 可从随包教学材料复测。

## 本版材料

提供 from、to、relation、from_group、to_group。一份无环分区依赖生成 dependency-map.json，图中的同阶段分区排在同一列。带反馈或其他循环的关系采用原结构和实际箭头。

在新的路径执行 `python3 raw_example.py NEW_DIRECTORY` 可通过随包教学数据复跑。
