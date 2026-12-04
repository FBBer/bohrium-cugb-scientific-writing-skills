# 学术 PPT 模板适配运行手册

### 实际材料与合同

用 path 相对于原始案例目录。文本证据 {path,line,through,quote}，行号从 1 起，through 可省略。PDF 用 {path,page,block,quote}，page 是物理页码从 1 起，block 可省，短语必须在该页或块唯一。表格用 {path,sheet,header,row,column}。JSON 用 {path,pointer}，pointer 遵从 RFC 6901。每次运行在 evidence.json 保留来源、位置、被使用的对象和文件摘要。

在 read 后打开 /app/work/originals.json 查看原材料、原始表头、PPT 版式和对象名。把当前设计写入 /app/work/design.json，用 atlas.py create。按当前原始 output_contract 对照字段；若要求专属键或嵌套结构，先用实际输出填写 /app/work/fields.json，再执行 atlas.py check --fields /app/work/fields.json。最后打开实际 PDF/PNG，并核对原生编辑对象。材料缺项用 limitations 写明受影响的结论或文件。

### 套用目标母版

original_deck、template 分别是实际原稿和模板。page_layouts 要与原稿页序一一对应，使用模板中真实唯一名称、[母版名,版式名] 或从 0 起的 [母版序号,版式序号]。遇到特殊徽标或预留侧栏，用 content_areas 的页码字符串指定 [x,y,w,h]，数值相对于目标画布。相对宽高为实际空间。版式关联由目标包提供；原文字、原生表格、图表数据、媒体和备注保留原对象关系。template-report.json 记录逐页映射。

多母版同名版式用母版加版式组合定位。打开投影逐页检查，遇到正文占位符与浮动物件争用时调整相应 content_areas 或选用适合的实际版式。没有起始稿时用模板和页级计划生成。

### 学术汇报的页级计划

template 为题目给的 PPTX 原件，audience、slide_count、duration（秒）、pace（每分钟中文字符或英文词）与当前任务一致。pages 每项使用 headline、takeaway、script、refs；支持 layout、seconds、transition 以及 context（每项 {text,ref}）。版式用唯一名称、[母版名,版式名] 或一对从 0 起的序号。question、answer、answer_ref、limit 留在备注供答问。脚本把实际发言量和过渡纳入最短讲述时间，独立分配未指定的时间，保持总时长。

每页可设置一个 exhibit。原论文图使用 {type:"figure",path,page,bbox,caption,label}，bbox 为从左上角量取的原 PDF 点坐标 [x0,y0,x1,y1]，caption 引用同页原图注。原生表格使用 {type:"table",path,columns,rows}；原生图表使用 {type:"chart",path,category,series,rows,label}，可设置 geometry:"line"。rows 是物理行。结果包括 talk.pptx、notes.md、page-evidence.json，以及由 PPTX 实际投影导出的 PDF 和每页 PNG。
