# 图形摘要使用说明

### 构造单页摘要
在 plan 顶层设置 abstract=true、title（研究问题）、design/text/ref（材料与方法）、scope/text/ref（结论边界）。pairs 的 data 用 file、sheet（若有多表）、header、subject、x（时间条件）、y（观测量）、levels（先后顺序）、level_labels、unit、y_label、change_label 和 missing。带空格或前言的工作表可指明物理表头。每组都检查两端是否存在。缺失记录出现在 missing_pairs，其他时点出现在 rows_other_levels。derived.json 有组内差、样本量、单位及四分位区间，mark-map.json 为点和连线给出物理行号；点可在 SVG 里按 ID 选中。其他数值图型（series、scatter、heat、interval）可用有原文依据的 finding。对于以机制图为核心的论文，采用 scene 自订结构，加上研究问题、方法、结论及适用范围，保留实际证据。

### 用原始文件执行
先打开 /input/case.json、/input/task.md 和题面指定的材料。路径以输入目录为根。确认实际交付对象、原始版式、尺寸、格式、修改范围和结果字段。先做能解释主要问题的一幅图或一页成果，在工作目录保存草稿，再完成其余输出。

从本技能目录调用（默认输入 /input，工作设计 /app/work/scene.json，交付 /app/output）：

    python run.py inspect
    python run.py make --plan /app/work/scene.json
    python run.py check

例中目录和内容只用于学习调用。对实际案例在工作目录填写全新的计划。对话先给研究发现或完成的改动，随后给证据定位、可编辑文件、预览和剩余限制。检查输出目录的 result.json 与真实交付文件逐项对应。

按原始 output_contract 填写真实返回值。plan.result 可嵌入所需 JSON 对象，使用 @case_id、@state、@native、@files、@evidence、@limits 引用实际结果；也可直接填真实标签、数组或数值。若任务另外给了 JSON Schema，用 --schema path 校验；对于文字合同，按原字段、类型、必填项提交对应的 schema。已成稿时执行 python run.py finish --result /app/work/response-structure.json 可重新生成并核验 result.json。

### 证据与视觉复核
ref 含 file 和 at，可加 quote 作原文子串校验。纯文本的 L3、L2-5，PDF:2 或 PDF:2:4 对应物理页/文本块，DOCX:3 为段落，PPTX:2:形状名 指原件中的对象，SVG:id 为 XML 对象名，JSON:/a/0 为 JSON 指针。表格图元保留 sheet、原始物理行号和字段。evidence.json 记录源文件的 SHA-256。更换输入后重新 make。
打开实际 PDF 和逐页 PNG，按投影或目标印刷尺寸看完整成品。核对图注、正负号、单位、图例、字体、边界、图层及裁剪范围；在原生文件选中一段文字和一个图元。确认修订对象和原指令一致。edit-plan.json 可连同原材料重新出图。rendered.json 给出实际出版尺寸、像素、字体和 PDF 可检索文本。需要 TIFF 时在计划填 exports=["tiff"]，并给实际目标 dpi。其他特殊格式、PDF 透明效果或出版色彩标准需使用环境列出的相应输出工具，重开成品核验。
若原材料不足，已得到证据的部分优先交付，limits 与实际缺项逐条相符。渲染失败时交付原生文件并在结果中记下具体导出错误。发现原数值歧义、错序、无效端点或单位缺失，回原材料解决后复跑。需要其他库时按环境资源清单选择可用实现。教学复现用 python example.py /一个全新的目录，例图与复测摘要见 CHECKS.md。

### 运行环境
Python 3.10 或以上。使用环境提供的库，独立环境可执行 pip install -r requirements.txt。SVG 导出需要系统 Cairo；Office 文件的真实预览需要可运行的 LibreOffice 或 soffice。中文稿需要环境提供中文字体，使用 fc-match 查看实际选择。resources.yaml 如有专门工具和模板，优先按当前任务选用。
