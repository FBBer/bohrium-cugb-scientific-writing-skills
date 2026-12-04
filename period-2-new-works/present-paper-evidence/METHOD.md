# 论文转学术 PPT运行手册

### 页面计划

指定 template 为原始 PPTX（若提供）、audience、duration_seconds、slide_count 和 slides。可用 pace 定义每分钟口语单元数。每页包含 title、claim、script、sources，可设 layout 或 [母版名, 版式名]、seconds、transition、scope。每个来源条目可以指向原 PDF 的物理页码及可搜索文本块。若需要表或图，在同页设下列一种数据面板。其他内容按同一源索引写进备注。

figure = {file, page, rect, label, source}，rect 为 PDF 点坐标 x0、y0、x1、y1，左上为原点，source 指向同一实际页的图注。table = {file, columns, rows}。chart = {file, category, series, rows}，series 列出表中表示曲线或柱状系列的列名，rows 为原始表的物理行号。

### 证据锚点与交付

文本 {file, line, end, quote}，行号从 1 起，end 可省。二维表 {file, sheet, header, row, column}，row 是源文件物理行，sheet 和 header 按需填写。PDF {file, page, block, quote}，page 从 1 起，用实际 PDF 页，block 来自 inventory，quote 用可核对的短语。同一定位允许绑定多个图元或页内主张。原稿不清晰时精确写明材料缺项。可用 plan.limitations 记录真实未决项。

原 SVG 局部编辑用 original_svg 与 changes，逐项给出 id、property、old、new、source。文字修改用 property 为 text。其他允许属性见 svg_revision.py。改动后重新打开源文件与输出，检查 ID、图元数量、当前编辑范围和实际预览。

读取 task.md、case.json、环境中 resources.yaml，使用已预装工具。脚本需要 Python 3.11+、jsonschema、PyMuPDF，会按入口使用 lxml、openpyxl、matplotlib、cairosvg、python-pptx。演示 PDF 由安装的 LibreOffice/soffice 产生。尊重任务指定的格式。在正式评测里，全部成果放在 /app/output。若模板或运行库缺少，说明具体受影响的原生文件或渲染。当前用户的材料和产物必须可重新定位，避免依赖外部下载。example.py 可在独立目录生成教学输入，正式工作从实际材料开始。
