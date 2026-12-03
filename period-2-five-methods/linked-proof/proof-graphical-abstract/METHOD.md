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

## 原图证据导航

在计划内填写 proof_links，每项指明 page、label、source.file 和 source.loc。标签有多处时补归一化 box；仅能从图像读取的区域明确写 visual 为 true。打开 linked-proof.pdf，点击可见文字下划线跳到已核对的原句，再点证据卡回到原页。deliver_proof 控制是否把校样放入交付目录。

让图中的主要发现可直接跳回有出处的材料，再返回原图。

## 本版计划片段

用当前材料里的文件名、字段、对象与来源替换下列教学数据。

```json
{
  "deliver_proof": true,
  "proof_links": [
    {
      "page": 1,
      "label": "计划采样时刻",
      "source": {
        "file": "source.md",
        "loc": "L1-1"
      },
      "object_id": "tick"
    },
    {
      "page": 1,
      "label": "设备日志",
      "source": {
        "file": "source.md",
        "loc": "L1-1"
      },
      "object_id": "log"
    }
  ]
}
```

原生 SVG 的同名节点可用 object_id 定位。链接程序还会在重开的 PDF 区域内重新核对文字。
