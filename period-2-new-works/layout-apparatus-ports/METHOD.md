# 实验装置与技术路线图运行手册

### 关系计划

必填 title、nodes 和 edges。节点包含 id、label、zone、rank。rank 是整数列号，同层同列可分区。关系包含 from、to、type 和可选 label。把实体与关系绑定原始位置。原始表的列正好等于这些字段时，可分别指定文件名或 {file, sheet, header}。需要解释条件或分离复杂子图时利用 caption，保留关系映射完整。关系类型为 flow、signal、transport、return、increases、inhibits、association、uncertain、binds、contains、evidence。contains 在 SVG 真正嵌套，同列表示。图片生成的源与实际交付 SVG 本身都需要可编辑。

装置节点可用 kind 选 tank、pump、gauge、sensor、filter。装置的 procedure 包含 step 和 label，可接带同名字段的原始表。原始文稿的简称、通路符号或箭头定义用 legend 覆盖。通过 dimensions_mm、dpi 适配要求。

### 证据锚点与交付

文本 {file, line, end, quote}，行号从 1 起，end 可省。二维表 {file, sheet, header, row, column}，row 是源文件物理行，sheet 和 header 按需填写。PDF {file, page, block, quote}，page 从 1 起，用实际 PDF 页，block 来自 inventory，quote 用可核对的短语。同一定位允许绑定多个图元或页内主张。原稿不清晰时精确写明材料缺项。可用 plan.limitations 记录真实未决项。

原 SVG 局部编辑用 original_svg 与 changes，逐项给出 id、property、old、new、source。文字修改用 property 为 text。其他允许属性见 svg_revision.py。改动后重新打开源文件与输出，检查 ID、图元数量、当前编辑范围和实际预览。

读取 task.md、case.json、环境中 resources.yaml，使用已预装工具。脚本需要 Python 3.11+、jsonschema、PyMuPDF，会按入口使用 lxml、openpyxl、matplotlib、cairosvg、python-pptx。演示 PDF 由安装的 LibreOffice/soffice 产生。尊重任务指定的格式。在正式评测里，全部成果放在 /app/output。若模板或运行库缺少，说明具体受影响的原生文件或渲染。当前用户的材料和产物必须可重新定位，避免依赖外部下载。example.py 可在独立目录生成教学输入，正式工作从实际材料开始。
