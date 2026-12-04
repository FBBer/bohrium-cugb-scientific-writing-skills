# 学术 PPT 编辑运行手册

### 编辑计划

deck 指向原始 PPTX，edits 中每项指定 kind、slide、old、new、source。kind 有 text、table、notes、chart。文本以 shape 的真实 id 或 name 定位，paragraph 和 occurrence 从 1 起。表格还需 cell [行, 列]。chart 指明实际 series 和 category，并要求 old 同缓存和嵌入工作簿一致。notes 只选实际备注正文。需要新建全套 PPT 时，提供 slides 列表、template、audience、duration_seconds、slide_count。每页提供 title、claim、script 和 sources。

### 证据锚点与交付

文本 {file, line, end, quote}，行号从 1 起，end 可省。二维表 {file, sheet, header, row, column}，row 是源文件物理行，sheet 和 header 按需填写。PDF {file, page, block, quote}，page 从 1 起，用实际 PDF 页，block 来自 inventory，quote 用可核对的短语。同一定位允许绑定多个图元或页内主张。原稿不清晰时精确写明材料缺项。可用 plan.limitations 记录真实未决项。

原 SVG 局部编辑用 original_svg 与 changes，逐项给出 id、property、old、new、source。文字修改用 property 为 text。其他允许属性见 svg_revision.py。改动后重新打开源文件与输出，检查 ID、图元数量、当前编辑范围和实际预览。

读取 task.md、case.json、环境中 resources.yaml，使用已预装工具。脚本需要 Python 3.11+、jsonschema、PyMuPDF，会按入口使用 lxml、openpyxl、matplotlib、cairosvg、python-pptx。演示 PDF 由安装的 LibreOffice/soffice 产生。尊重任务指定的格式。在正式评测里，全部成果放在 /app/output。若模板或运行库缺少，说明具体受影响的原生文件或渲染。当前用户的材料和产物必须可重新定位，避免依赖外部下载。example.py 可在独立目录生成教学输入，正式工作从实际材料开始。
