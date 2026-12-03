# 学术 PPT 模板与格式适配的接口与检查

starting_deck、template、layouts 选择真实原稿、目标母版和逐页布局。content_region 可用 layout-body 自动读取所选版式的正文区域，也可给实际测量的归一化 [x,y,w,h]。content_regions 以页码字符串作键覆盖个别页。保持内容组相对位置，原生表格内部列宽和行高同步变换。content-fit.json 列出来源和目标内容框、每个对象的新旧定位、边界与宽高比误差。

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

## 原图证据导航

在计划内填写 proof_links，每项指明 page、label、source.file 和 source.loc。标签有多处时补归一化 box；仅能从图像读取的区域明确写 visual 为 true。打开 linked-proof.pdf，点击可见文字下划线跳到已核对的原句，再点证据卡回到原页。deliver_proof 控制是否把校样放入交付目录。

将母版迁移后的页标题或数字与适用的原稿位置连接。

## 本版计划片段

用当前材料里的文件名、字段、对象与来源替换下列教学数据。

```json
{
  "deliver_proof": true,
  "proof_links": [
    {
      "page": 1,
      "label": "Monthly observations at Mauna Loa",
      "source": {
        "file": "source.md",
        "loc": "L3-3"
      }
    },
    {
      "page": 2,
      "label": "Source observations (ppm)",
      "source": {
        "file": "source.md",
        "loc": "L3-3"
      }
    }
  ]
}
```

原生 SVG 的同名节点可用 object_id 定位。链接程序还会在重开的 PDF 区域内重新核对文字。
