# 图形摘要运行手册

### 摘要计划

有定量证据时，title 提出研究问题，data 指明 file、kind、x、y、unit，按原数据提供 numeric_x、series、error、error_meaning 或配对的 pair、condition、levels。design 和 scope 每项含 label、text、source。可补充 result_text 和 result_source 声明实际报告的主要比较。选择图型应符合读者所需比较，保留原单位及符号。

若证据为定性，用 nodes、edges 和 caption 推进设计到结果。nodes 为 id、label、zone、rank、source。edges 为 from、to、type、source。阅读线突出主结果，弱证据放在图注或以独立的连接类型表达。

### 证据锚点与交付

文本 {file, line, end, quote}，行号从 1 起，end 可省。二维表 {file, sheet, header, row, column}，row 是源文件物理行，sheet 和 header 按需填写。PDF {file, page, block, quote}，page 从 1 起，用实际 PDF 页，block 来自 inventory，quote 用可核对的短语。同一定位允许绑定多个图元或页内主张。原稿不清晰时精确写明材料缺项。可用 plan.limitations 记录真实未决项。

原 SVG 局部编辑用 original_svg 与 changes，逐项给出 id、property、old、new、source。文字修改用 property 为 text。其他允许属性见 svg_revision.py。改动后重新打开源文件与输出，检查 ID、图元数量、当前编辑范围和实际预览。

读取 task.md、case.json、环境中 resources.yaml，使用已预装工具。脚本需要 Python 3.11+、jsonschema、PyMuPDF，会按入口使用 lxml、openpyxl、matplotlib、cairosvg、python-pptx。演示 PDF 由安装的 LibreOffice/soffice 产生。尊重任务指定的格式。在正式评测里，全部成果放在 /app/output。若模板或运行库缺少，说明具体受影响的原生文件或渲染。当前用户的材料和产物必须可重新定位，避免依赖外部下载。example.py 可在独立目录生成教学输入，正式工作从实际材料开始。
