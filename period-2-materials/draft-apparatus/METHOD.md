# 实验装置与技术路线图的接口与检查

新建的计划以 `title, groups, nodes, edges` 为骨架。groups 项用 id、label、可选 color。nodes 项用 id、group、label、sources，可加 row 调整同组次序。edges 项用 from、to、type、sources，可加 id、label。类型可用 flow、sequence、activates、inhibits、binds、association、transfer、signal、feedback、evidence、inferred；间接作用可在保留原类型的同时设 certainty 为 indirect。legend 将本次实际使用的类型映成目标语言。width_mm 控制物理宽度，dpi 控制印刷预览，caption 保存材料条件。

修原图时，计划直接填写 starting_svg 和 edits。每个 edits 项用原元素 id；改文字填 old 和 text，改视觉属性填 attributes 对象。按唯一的原字串或原 ID 执行，多个同名对象先到 inventory.json 核实。运行产生 edit-log.json 及同一渲染器的逐页 comparison 记录；原始输入保留。

装置节点的 kind 可用 tank、pump、sensor、vessel。procedure 项用 label、sources；route_title 给出可选的技术路线名称。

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

## 物理版面适配

在 layout_fit 指定 SVG 的 size_mm、margin_mm，或用 frames 为 PPT 指定 page、id/name、box（x、y、宽、高）、preferred_pt、minimum_pt。程序保留原始内容，字号不足时报告具体页。已有原稿且只授权局部勘误时用 copy 为 true，检查派生副本。最后查看 layout-fit.json 的实际 PDF 读回结果。

用同一比例安放管路和信号线；已有底图可另交排版副本。

## 本版计划片段

用当前材料里的文件名、字段、对象与来源替换下列教学数据。

```json
{
  "layout_fit": {
    "size_mm": [
      180.0,
      108.05
    ],
    "margin_mm": 4,
    "copy": false
  },
  "deliver_fit": true
}
```

## 从原材料起稿

from、to、relation 描述独立管线或信号。flow、transfer、feedback、signal 分别对应不同的线型与端点，有设备类别时可填 from_kind、to_kind。--stages 步骤.tsv 可加入原始操作记录的步骤栏。

在技能目录运行 `python3 run.py draft --help`。原始输入默认在 /input，工作目录在 /app/work，交付在 /app/output。各阶段可指定 --input、--work，需要时用 --output（build、finish）和 --plan。同名已有计划会保留；--refresh 只替换未经编辑的自动初稿。需要和人工稿并存时给 --plan 一个新文件名。

```sh
python3 run.py draft --source flow.tsv --width-mm 170 --height-mm 105
```

## 新一轮复核

回流条件使用 feedback 或回流。新绘的装置图将不同端点间的回流布置在装置下方。物料输送和测量信号沿各自通道，保留实际物理画幅与操作步骤原行。
