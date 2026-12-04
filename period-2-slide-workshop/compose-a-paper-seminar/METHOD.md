# 原件与操作

operation 取 compose。顶层提供 template、layout、audience、seconds、slide_count、pace 以及 pages。版式支持名称或 [母版索引, 版式索引]，索引从零开始。演讲总秒数等于各页秒数，pace 为每分钟语音单位数，中文字和英文词分别计量。
每页包含 title、claim、seconds、sources 和 notes，可给 transition、question、explanation、credit、exhibit。题面提供的 body_placeholder 用原始占位符 idx。exhibit.type 为 crop 时，file、page、clip 和 anchor 定位原 PDF。clip 为从左上起算的 [x0,y0,x1,y1]，单位为 PDF 点。anchor 给出同页源文本块，anchor_position 取 inside、above 或 below，表示来源锚点与裁切框的相对位置。导出记录包括裁切区域和实际嵌入图片的散列值。exhibit.type 为 table 时，headers 为列标题，rows 为二维来源定位表。每一格读取真实值，列标题写明单位。
如果原文只介绍方法，重点展示模型、适用条件与已报告的例子。数值性能主张必须能定位到原材料。公式、图或表来自引用文献时，在讲稿和页内来源中标明归属。

exhibit.type=diagram 可绘制可编辑示意图。layers 为有来源的图层，每层提供 name、source、color 和 marks。位置使用 0 到 1 的框内坐标。line 的参数为两端横纵坐标，point 为横纵坐标，label 为横纵坐标、相对宽度和文字。caption 中标明示意图，给实测点位或数值时须有对应原件。标题中的科学单位保留原大小写。

## 原始证据与交付

source / sources 里的每项需要 file，并指定物理定位。PDF 可用 page 与 block（从 1 开始，以 inspect 给出的块序为准），可补 quote 检验原文片段。Excel 用 sheet 和 cell，CSV/TSV 用 row、field、可选 header。文本用 line，演示可用 slide 和 shape_id。evidence.json 中保留原件散列与定位。原合同有专门的返回结构时，把真实字段写到 plan.result，可嵌套 @case_id、@native、@status、@files、@evidence、@limits、@map、@pages。若合同是外部 JSON Schema，使用 --schema。若合同是文字，按其字段和类型写相应的校验规则。收到缺件时保留有证据的部分，在 limits 中逐条说明。
交付包含可重新编辑的 presentation.pptx、实渲 PDF、每页 PNG、来源、编辑计划与结构化结果。核对调用成功后，仍需按实际播放尺寸查看每页，特别留意裁边、字形、单位、表格行与讲稿内容。渲染条件缺失时，原生稿与部分完成状态一并保留。原任务要求的特殊格式或文件命名依 case.json 填写。
Python 3.10+。首次单独安装可执行 pip install -r requirements.txt。导出使用已有 LibreOffice 或 soffice 和本机中文字体，工作目录读写均在输入和交付所在设备。请使用当前运行环境的 resources.yaml 选择已配工具。


## 从零复现教学案例

    python example.py /tmp/new-slide-example

这份演示的原始材料由 teaching.py 在本地生成。正式任务读取组织方给出的原件。
