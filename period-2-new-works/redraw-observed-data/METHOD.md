# 科研数据图表运行手册

### 绘图计划

必填 title、data。data 指明 file、kind、x、y，和实际单位 unit。支持 CSV、TSV、XLSX 及 sheet、header。kind 可选 line、scatter、bar、paired。明确 numeric_x、x_label、y_label、series、error、error_meaning，保留相应原始列。明确坐标界需要 ylim，柱图包含零。paired 使用 pair、condition、levels、y，levels 按基准到比较的次序。配对差在运行时由原始行计算。图中的统计检验或误差定义使用题目提供的证据。

按来源用 note 给出数据口径。遇到原任务的箱线、热图或指定多面板，直接用工具中可用的 Matplotlib 以实际值生成，保留可运行源、图元映射和等比例实际预览。不要将另一种图型冒充指定图型。

### 证据锚点与交付

文本 {file, line, end, quote}，行号从 1 起，end 可省。二维表 {file, sheet, header, row, column}，row 是源文件物理行，sheet 和 header 按需填写。PDF {file, page, block, quote}，page 从 1 起，用实际 PDF 页，block 来自 inventory，quote 用可核对的短语。同一定位允许绑定多个图元或页内主张。原稿不清晰时精确写明材料缺项。可用 plan.limitations 记录真实未决项。

原 SVG 局部编辑用 original_svg 与 changes，逐项给出 id、property、old、new、source。文字修改用 property 为 text。其他允许属性见 svg_revision.py。改动后重新打开源文件与输出，检查 ID、图元数量、当前编辑范围和实际预览。

读取 task.md、case.json、环境中 resources.yaml，使用已预装工具。脚本需要 Python 3.11+、jsonschema、PyMuPDF，会按入口使用 lxml、openpyxl、matplotlib、cairosvg、python-pptx。演示 PDF 由安装的 LibreOffice/soffice 产生。尊重任务指定的格式。在正式评测里，全部成果放在 /app/output。若模板或运行库缺少，说明具体受影响的原生文件或渲染。当前用户的材料和产物必须可重新定位，避免依赖外部下载。example.py 可在独立目录生成教学输入，正式工作从实际材料开始。
