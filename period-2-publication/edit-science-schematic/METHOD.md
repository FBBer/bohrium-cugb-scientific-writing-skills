# 科研示意图生成与编辑的接口与检查

新建仍用 groups、nodes、edges。每条边可以填写 label 作为图中可读的关系名。默认 figure.svg 同时包含网络和逐条定位表，network.svg 保留单独的网络。如果规定主画布只能有网络，使用 composition 设置为 network，逐边表另写 relationship-view.svg。relation-register.json 记录行 ID 与实体。编辑已有 SVG 时，svg-object-diff.json 比较有稳定 ID 的子树。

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

检查 `$D/output/result.json`、实际可编辑文件及对应的渲染预览。多次重画应指向同一版输入和计划。版本 4.0，使用 Python 3.10+ 与 Linux 或 macOS。用镜像已有的 PyMuPDF、Pillow、lxml；示意图导出还需要 CairoSVG 与 Cairo 或 Inkscape，数据图使用 matplotlib 和 openpyxl（XLSX），演示稿使用 python-pptx 及 LibreOffice。可通过 fontconfig 查找本机包含目标文字的字体；推荐 Noto Sans CJK SC。渲染失败会留下可编辑稿、实际错误与 partial 状态。

## 复核与其他格式

先看缩略图判断阅读顺序，再放大核对标注与原材料；对编辑工作并看原件与成品。定位相同内容时必须补足页、行、表列、实验条件。示例使用可编辑 SVG 或原生 PPTX，PDF 是实际导出件，PNG 可用来查看结果。其他强制格式、复杂外部媒体或多面板构图按案例用原生工具补做，核对相对路径和真实内容。自行产生额外交付物时，可用 `python3 casework.py deliver -h` 查看如何把真实输出和自定义字段绑定到原契约。

原始材料没有提供的关系、数值、显著性和额外推论应列为待核。来源匹配和文件检查只验证对应证据与技术结构；最后要逐项判断该证据能否支撑图面或页级主张。

## 逐项复核

facts 为可选数组。每项给出 id、kind、object（figure 或 id:图元ID）、text（成品中可见的原文），以及 sources（file、loc、quote）。脚本反查原始附件和成品对象；文献支持的因果强度仍需结合原段判断。含测量的主张可另给 measurement，包含 operation、cells、expected、unit。cells 按运算顺序列出 file、row、column，XLSX 另给 sheet。行从 1 开始并包含表头。difference 取第一项减第二项，ratio 取第一项除以第二项，percent_change 用第二项绝对值作分母；有依据的逐位舍入由 decimals 指定。原始缺测不填零。

若材料区分接口或信号端，给相关 nodes 添加 ports 名称数组，在对应边用 from_port、to_port 指向原件中的名称。成图时检查端口存在，并将两个端点、关系类型和来源位置保留在可编辑连线的属性及说明中。

数值必须同时出现在实际图元或页面，且等于来源复算值。若可见句子包含多个数，measurement.visible_span 指定只含目标数的原句片段，例如“相差 3 cm”。mean_paired_difference 读取按（后、前）排列的成对单元格，报告配对差值的算术均值。计划可给 answer，包含 conclusion、evidence（facts 的 ID 列表）、scope；成功复核后，findings.md 和主结果会包含真实结论、来源与范围。

论文图表的物理页、图号、原图注与邻近图像的坐标保存在工作区 figure-candidates.json。命令 python3 paper_index.py 论文.pdf --page 5 --preview /app/work/原页.png 可叠加图注和图像候选边界。看过原页后再确定裁图，保留坐标轴、图例与单位。纯矢量、多图拼页或扫描材料需要逐页目视定位。来源可用图号定位，如 p5/Figure 1。

## 成品校样与交付

以 example.json 中的完整 plan 为可运行参考。用 example.py 写入新的练习目录，按 SKILL.md 运行 inspect、build 和 finish。各选项只在原任务授权的范围内使用。

- reading_note 需要 text 和可唯一定位的 sources。图稿会在下沿延展画布。已有固定画幅或仅许可改某个图元时，应改那个原生对象。幻灯片另填 slide、box（归一化的 x、y、宽、高）及 size_pt。先用整页预览选取空区。
- protect_objects 以 SVG 唯一 id 或 PPT 的 slide 与数字 id 指定受保护对象。scope 可为 object 或 text。母版迁移应保护文字或表值，避免把允许改变的几何当成错误。
- page_proof 可以设置 size_mm、tolerance_mm、min_font_pt 和 regions。每个 region 填 page、box（左、上、右、下，0 至 1）和 contains。focus 使用相同坐标，另填 label，将页面与局部并排导出。
- press 可选 format（tiff 或 png）、dpi 和 pages。raster 从最终 PDF 的物理尺寸生成。打印后用 100% 比例阅读标签；PPT 的 PNG 只作预览，交付 .pptx 保留原生对象。
- 在 plan.filenames 填入规定的相对文件名。完工后打开 delivery-index.json 的 editable 和 rendered_pdf，再回到列出的证据。result.json 的状态与实际校验一致；保留的问题记录在 open_questions。
