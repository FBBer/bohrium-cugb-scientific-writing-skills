# 论文转学术 PPT的接口与检查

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

检查 `$D/output/result.json`、实际可编辑文件及对应的渲染预览。多次重画应指向同一版输入和计划。版本 4.0，使用 Python 3.10+ 与 Linux 或 macOS。用镜像已有的 PyMuPDF、Pillow、lxml；示意图导出还需要 CairoSVG 与 Cairo 或 Inkscape，数据图使用 matplotlib 和 openpyxl（XLSX），演示稿使用 python-pptx 及 LibreOffice。可通过 fontconfig 查找本机包含目标文字的字体；推荐 Noto Sans CJK SC。渲染失败会留下可编辑稿、实际错误与 partial 状态。

## 复核与其他格式

先看缩略图判断阅读顺序，再放大核对标注与原材料；对编辑工作并看原件与成品。定位相同内容时必须补足页、行、表列、实验条件。示例使用可编辑 SVG 或原生 PPTX，PDF 是实际导出件，PNG 可用来查看结果。其他强制格式、复杂外部媒体或多面板构图按案例用原生工具补做，核对相对路径和真实内容。自行产生额外交付物时，可用 `python3 casework.py deliver -h` 查看如何把真实输出和自定义字段绑定到原契约。

原始材料没有提供的关系、数值、显著性和额外推论应列为待核。来源匹配和文件检查只验证对应证据与技术结构；最后要逐项判断该证据能否支撑图面或页级主张。

## 逐项复核

facts 为可选数组。每项给出 id、kind、object（slide:2、slide:2/notes 或 slide-2/shape-5/R3C2）、text（成品中可见的原文），以及 sources（file、loc、quote）。脚本反查原始附件和成品对象；文献支持的因果强度仍需结合原段判断。含测量的主张可另给 measurement，包含 operation、cells、expected、unit。cells 按运算顺序列出 file、row、column，XLSX 另给 sheet。行从 1 开始并包含表头。difference 取第一项减第二项，ratio 取第一项除以第二项，percent_change 用第二项绝对值作分母；有依据的逐位舍入由 decimals 指定。原始缺测不填零。

原 PPT 的 slide-locations.json 保留表格行列、图表分类和各数据系列、每页备注及已定位的文字。可以用 brief.py 附加 --file 限定原稿。读取 notes 不会为原本没有备注的页面创建备注页。

创建新页面时，若问题关注差值，可给页面 comparison（file、category、before、after、unit、label、box）。图中显示 after 减 before 的原生可编辑条形；原始两值、差数、单位和行号存入 slide-map.json。rehearsal.json 从实际备注生成各页预计时长与讲述量，供排练调整。

数值必须同时出现在实际图元或页面，且等于来源复算值。若可见句子包含多个数，measurement.visible_span 指定只含目标数的原句片段，例如“相差 3 cm”。mean_paired_difference 读取按（后、前）排列的成对单元格，报告配对差值的算术均值。计划可给 answer，包含 conclusion、evidence（facts 的 ID 列表）、scope；成功复核后，findings.md 和主结果会包含真实结论、来源与范围。

论文图表的物理页、图号、原图注与邻近图像的坐标保存在工作区 figure-candidates.json。命令 python3 paper_index.py 论文.pdf --page 5 --preview /app/work/原页.png 可叠加图注和图像候选边界。看过原页后再确定裁图，保留坐标轴、图例与单位。纯矢量、多图拼页或扫描材料需要逐页目视定位。来源可用图号定位，如 p5/Figure 1。

## 成品校样与交付

以 example.json 中的完整 plan 为可运行参考。用 example.py 写入新的练习目录，按 SKILL.md 运行 inspect、build 和 finish。各选项只在原任务授权的范围内使用。

- reading_note 需要 text 和可唯一定位的 sources。图稿会在下沿延展画布。已有固定画幅或仅许可改某个图元时，应改那个原生对象。幻灯片另填 slide、box（归一化的 x、y、宽、高）及 size_pt。先用整页预览选取空区。
- protect_objects 以 SVG 唯一 id 或 PPT 的 slide 与数字 id 指定受保护对象。scope 可为 object 或 text。母版迁移应保护文字或表值，避免把允许改变的几何当成错误。
- page_proof 可以设置 size_mm、tolerance_mm、min_font_pt 和 regions。每个 region 填 page、box（左、上、右、下，0 至 1）和 contains。focus 使用相同坐标，另填 label，将页面与局部并排导出。
- press 可选 format（tiff 或 png）、dpi 和 pages。raster 从最终 PDF 的物理尺寸生成。打印后用 100% 比例阅读标签；PPT 的 PNG 只作预览，交付 .pptx 保留原生对象。
- 在 plan.filenames 填入规定的相对文件名。完工后打开 delivery-index.json 的 editable 和 rendered_pdf，再回到列出的证据。result.json 的状态与实际校验一致；保留的问题记录在 open_questions。

有论文原图时，figure_slides.py 接受 PDF 文件名、含 label 与 quote 的请求数组以及输出 JSON 路径；--input 指定原材料目录。按唯一图注解析真实页码和候选裁区，多图相邻时须检查原页并给出 clip_pt。将生成的 picture 和 sources 放进对应页面，再核对轴、图例和使用许可。

对需讲解的定量主张，slides[].metric 可以从原始单元格计算 value、difference 或 mean_paired_difference，再写进可编辑的大号数值。对照 example.json 的 measurement、box 和适用范围；算不出已声明的值时会保留错误以便复查。

## 材料驱动出稿

在计划中用 source_cards 声明 file、where、column 和 to（JSON Pointer）。定稿表每次只命中一行。字段可由原始 CSV、TSV 或 XLSX 的指定工作表提供；连续记录可用 columns 映射为对象数组。检查 work/resolved-plan.json 与 bound-source-cells.json。若案例需要字段对照，设置 deliver_cards 为 true。

论文页、图题或定稿清单可以按记录直接生成或修改对应幻灯页。

## 本版计划片段

用当前材料里的文件名、字段、对象与来源替换下列教学数据。

```json
{
  "source_cards": [
    {
      "file": "editorial-cards.tsv",
      "where": {
        "field": "/title"
      },
      "column": "approved",
      "to": "/title"
    },
    {
      "file": "editorial-cards.tsv",
      "where": {
        "field": "/slides/0/title"
      },
      "column": "approved",
      "to": "/slides/0/title"
    }
  ],
  "deliver_cards": true
}
```
