# 科研数据图表生成与编辑的接口与检查

需要比较两条件的同一对象时，将 kind 设置为 paired。data 提供 file、pair、condition、levels、y，XLSX 还可声明 sheet、header_row，嵌套 JSON 可声明 pointer。levels 的方向有意义。pair_names 可把 ID 映为可读名称，pair_label 标记单位，level_labels、ylabel、difference_label、caption 标记所用量纲。空白保留。重复的配对键与条件须回原表厘清。data-map.json 保留每个来源位置、两条件原值、差值、完整配对数及均值。原任务指定折线、散点或柱图时使用对应几何。

已定位的材料可以用 source-to-objects.json 反查所有受影响的图元或页面。

计划给出 title、kind（scatter、line、bar）、xlabel、ylabel、data。data 用 file、x、y 指定真实列，可加 series、x_type（number/category）、error 和 error_definition；JSON 可用 pointer 指到原始行对象数组（含 case.json 内嵌数据），JSONL 用原行号。XLSX 可指定 sheet 与 header_row（从 1 起），文本表可指定 delimiter。width_mm、height_mm、dpi、xlim、ylim 控制导出；截断柱形坐标需给出 scale_note 并在解释中明示。每个有效观测对应 SVG 图元 ID、原始记号和 file/location，见 data-map.json。若任务需要热图、分面等超出这三个图型的表达，可用镜像的 matplotlib 从原表生成相应的可编辑 SVG、数据映射及预览，按原案例交付。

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

横纵轴用原始列名指定。--graph scatter、line 或 bar 可保留原始系列。配对数据使用 --graph paired --pair 对象列 --condition 条件列 --levels 基准组 比较组 --y 测量列。差值为后者减前者。

在技能目录运行 `python3 run.py draft --help`。原始输入默认在 /input，工作目录在 /app/work，交付在 /app/output。各阶段可指定 --input、--work，需要时用 --output（build、finish）和 --plan。同名已有计划会保留；--refresh 只替换未经编辑的自动初稿。需要和人工稿并存时给 --plan 一个新文件名。

```sh
python3 run.py draft --source measurements.csv --x time --y signal --unit mV --graph line
```

## 新一轮复核

生成散点、折线或分组柱图时可加 --error sd_g --error-definition "样本标准差（g）"。误差字段来自原表，零长度可保留，缺测范围留空。组选项只改变图上的文字换行，原值进入 data-map.json。
