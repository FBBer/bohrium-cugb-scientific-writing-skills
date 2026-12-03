# 学术汇报内容组织的接口与检查

新建计划包含 template（有模板时）、slides、slide_count、duration_seconds、audience。每页用 title、body（段落数组）、sources、notes、seconds，可加 role、transition、qa、source_label 和 layout；layout 允许真实名称或 {master,index}（从 0 起）。picture 用 file，PDF 加 page（物理页从 1 起）、可选 clip_pt=[x0,y0,x1,y1]。table 用 rows；chart 从实际 CSV 用 file、category、series（宽表列名）、unit、kind（bar/line）生成带数据工作簿的原生图。box 是相对页面的 [左,上,宽,高]；body_box 可与图表错开。逐页来源、时间和可编辑产物见 slide-map.json、timing.json、speaker-notes.md。

修订原稿的计划用 starting_deck 和 edits，每项用 slide（从 1 起）、shape_id 或 name、old、text、sources。表格另加 cell=[行,列]（从 1 起）；备注可指定 target 为 notes。迁入模板用 starting_deck、template、layouts，逐页填真实布局，主文件与来源都可继续编辑；页级映射与原件摘要见 edit-log.json。同一任务包含局部修订和迁模板时，同时给出 starting_deck、template 与 edits；按原页修订后自动迁入新母版，修改记录包含两步的来源。

## 最小调用示例

在本 Skill 目录内，用一个新的可写目录运行下列示例。example.py 只生成标明为教学示例的材料；比赛运行读取本次实际附件。

```sh
D=$(mktemp -d)
python3 example.py "$D"
python3 run.py inspect --input "$D/input" --work "$D/work" --output "$D/output"
python3 run.py build --input "$D/input" --work "$D/work" --output "$D/output"
```

检查 `$D/output/result.json`、实际可编辑文件及对应的渲染预览。多次重画应指向同一版输入和计划。版本 3.0，使用 Python 3.9+。用镜像已有的 PyMuPDF、Pillow、lxml；示意图导出还需要 CairoSVG 与 Cairo 或 Inkscape，数据图使用 matplotlib 和 openpyxl（XLSX），演示稿使用 python-pptx 及 LibreOffice。可通过 fontconfig 查找本机包含目标文字的字体；推荐 Noto Sans CJK SC。渲染失败会留下可编辑稿、实际错误与 partial 状态。

## 复核与其他格式

先看缩略图判断阅读顺序，再放大核对标注与原材料；对编辑工作并看原件与成品。定位相同内容时必须补足页、行、表列、实验条件。示例使用可编辑 SVG 或原生 PPTX，PDF 是实际导出件，PNG 可用来查看结果。其他强制格式、复杂外部媒体或多面板构图按案例用原生工具补做，核对相对路径和真实内容。自行产生额外交付物时，可用 `python3 casework.py deliver -h` 查看如何把真实输出和自定义字段绑定到原契约。

原始材料没有提供的关系、数值、显著性和额外推论应列为待核。来源匹配和文件检查只验证对应证据与技术结构；最后要逐项判断该证据能否支撑图面或页级主张。

## 逐项复核

facts 为可选数组。每项给出 id、kind、object（slide:2、slide:2/notes 或 slide-2/shape-5/R3C2）、text（成品中可见的原文），以及 sources（file、loc、quote）。脚本反查原始附件和成品对象；文献支持的因果强度仍需结合原段判断。含测量的主张可另给 measurement，包含 operation、cells、expected、unit。cells 按运算顺序列出 file、row、column，XLSX 另给 sheet。行从 1 开始并包含表头。difference 取第一项减第二项，ratio 取第一项除以第二项，percent_change 用第二项绝对值作分母；有依据的逐位舍入由 decimals 指定。原始缺测不填零。

原 PPT 的 slide-locations.json 保留表格行列、图表分类和各数据系列、每页备注及已定位的文字。可以用 brief.py 附加 --file 限定原稿。读取 notes 不会为原本没有备注的页面创建备注页。

创建新页面时，若问题关注差值，可给页面 comparison（file、category、before、after、unit、label、box）。图中显示 after 减 before 的原生可编辑条形；原始两值、差数、单位和行号存入 slide-map.json。rehearsal.json 从实际备注生成各页预计时长与讲述量，供排练调整。

数值必须同时出现在实际图元或页面，且等于来源复算值。若可见句子包含多个数，measurement.visible_span 指定只含目标数的原句片段，例如“相差 3 cm”。mean_paired_difference 读取按（后、前）排列的成对单元格，报告配对差值的算术均值。计划可给 answer，包含 conclusion、evidence（facts 的 ID 列表）、scope；成功复核后，findings.md 和主结果会包含真实结论、来源与范围。

论文图表的物理页、图号、原图注与邻近图像的坐标保存在工作区 figure-candidates.json。命令 python3 paper_index.py 论文.pdf --page 5 --preview /app/work/原页.png 可叠加图注和图像候选边界。看过原页后再确定裁图，保留坐标轴、图例与单位。纯矢量、多图拼页或扫描材料需要逐页目视定位。来源可用图号定位，如 p5/Figure 1。

## 从原材料起稿

支持带二级小标题的 Markdown 原提纲或 title、claim、notes 原表。指定 --seconds 时，各页时长之和恰为该预算，讲者备注保留原陈述全文。可指定 --evidence-table 记录.csv --on-slide 2，以原生表格展示小型证据表，或用 --comparison 指向对比数据。

在技能目录运行 `python3 run.py draft --help`。原始输入默认在 /input，工作目录在 /app/work，交付在 /app/output。各阶段可指定 --input、--work，需要时用 --output（build、finish）和 --plan。同名已有计划会保留；--refresh 只替换未经编辑的自动初稿。需要和人工稿并存时给 --plan 一个新文件名。

```sh
python3 run.py draft --source outline.md --audience "实验室成员" --seconds 180
```

对比数据来自独立原表时，可用 --comparison measures.csv --on-slide 2 --category check --before reference --after measured --unit mm。在指定页生成可编辑差值图，各点的原值和原行进入 slide-map.json。

## 新一轮复核

大纲表可填 seconds、role、transition、qa。有指定时长时遵守原表，剩余时间按讲稿及过渡文字分配。讲者备注带过渡和问答；时长、来源与职责写入 timing.json。带正负差值的原生图表保留 PPT 数据，导出的图形核对符号及零线。

## 含出处的成品

汇报提纲支持 native layout 的确切名称列 layout，也支持零基的“母版索引/版式索引”。提供 PowerPoint 模板、页数、受众与总时长后，读取真实标题和正文占位符，图文使用母版留下的空间。

~~~sh
python3 run.py draft --source agenda.tsv --references references.tsv --template research-template.pptx --slide-count 3 --seconds 135
~~~

逐页证据表字段为 slide、file、loc、quote、kind、clip。kind=text 指向原文或原表定位。kind=figure 采用 p物理页/Figure 编号及图注的准确引文。多图时用 clip 给原 PDF 的点坐标。每页至少有一个可定位出处，遇到引文漂移、页数不符或目标版式空间不足时检查源材料和计划。逐页映射、备注和 presenter-guide.md 一起复阅。

[用实际材料生成的预览](https://github.com/FBBer/bohrium-cugb-scientific-writing-skills/blob/cugb-p2-three-evidence-20261203/period-2-showcase/paced-research-talk.png)。运行 `python3 raw_example.py NEW_FOLDER` 可从随包教学材料复测。

## 本版材料

提纲字段包含 title、claim、notes 和可选的 spoken、seconds。spoken 是作者提供的口播句，余下的原文留在补充备注。阅读 pace-report.json 核对每页用时和稿量。

在新的路径执行 `python3 raw_example.py NEW_DIRECTORY` 可通过随包教学数据复跑。
