# 原件与操作

operation 取 adapt。deck 是真实起始 PPTX，template 是真实目标 PPTX，两份文件各自保留。pages 必须与原稿页序逐一对应。每页用 layout（名称或零起点的 [母版,版式]），placeholder_map（键为原对象 ID，值为目标占位符 idx）以及 source 保留原稿来源。inspect 同时列出母版、版式、占位符和原对象。
source_frame_pt 用 [左,上,宽,高] 定义旧内容区，单位是 PowerPoint 磅。目标区用 target_slot 或 target_frame_pt。原稿的图片、组合、表格和图表保留原对象并等比移动至目标区。scale_explicit_text=true 将内容区的显式字号按同比例缩放。映射的标题通过目标占位符继承位置、字体和颜色。检查压缩后的投影字号。模板页及原稿已有的证据位置可用 evidence 按对象 ID 指定。输入页内存在原占位符时需对照其实际角色逐项映射。模板导入保留内部主题、母版资源与外部超链接。图表数据源、原讲者备注和嵌入文件沿用原稿。
不等比例迁移时，版心空白可以保留。某页跨过目标页脚或内容区时，根据该页内容调节原始取景框、目标槽位或选择全幅版式，把实质改动列入交付说明。

填入图表、表格和图片的占位符保留其原生几何对象。表格按目标槽位调整行高与列宽，图片保持原始外框比例。在原始源框特别小时，可设 max_content_scale 限制放大倍数。scale_explicit_text 作用于页内正文和表格的显式字号。图表部件保留原始字体大小，按实际投影大小检查。

## 原始证据与交付

source / sources 里的每项需要 file，并指定物理定位。PDF 可用 page 与 block（从 1 开始，以 inspect 给出的块序为准），可补 quote 检验原文片段。Excel 用 sheet 和 cell，CSV/TSV 用 row、field、可选 header。文本用 line，演示可用 slide 和 shape_id。evidence.json 中保留原件散列与定位。原合同有专门的返回结构时，把真实字段写到 plan.result，可嵌套 @case_id、@native、@status、@files、@evidence、@limits、@map、@pages。若合同是外部 JSON Schema，使用 --schema。若合同是文字，按其字段和类型写相应的校验规则。收到缺件时保留有证据的部分，在 limits 中逐条说明。
交付包含可重新编辑的 presentation.pptx、实渲 PDF、每页 PNG、来源、编辑计划与结构化结果。核对调用成功后，仍需按实际播放尺寸查看每页，特别留意裁边、字形、单位、表格行与讲稿内容。渲染条件缺失时，原生稿与部分完成状态一并保留。原任务要求的特殊格式或文件命名依 case.json 填写。
Python 3.10+。首次单独安装可执行 pip install -r requirements.txt。导出使用已有 LibreOffice 或 soffice 和本机中文字体，工作目录读写均在输入和交付所在设备。请使用当前运行环境的 resources.yaml 选择已配工具。


## 从零复现教学案例

    python example.py /tmp/new-slide-example

这份演示的原始材料由 teaching.py 在本地生成。正式任务读取组织方给出的原件。
