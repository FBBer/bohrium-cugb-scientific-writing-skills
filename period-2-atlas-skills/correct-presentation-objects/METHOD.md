# 学术 PPT 编辑运行手册

### 实际材料与合同

用 path 相对于原始案例目录。文本证据 {path,line,through,quote}，行号从 1 起，through 可省略。PDF 用 {path,page,block,quote}，page 是物理页码从 1 起，block 可省，短语必须在该页或块唯一。表格用 {path,sheet,header,row,column}。JSON 用 {path,pointer}，pointer 遵从 RFC 6901。每次运行在 evidence.json 保留来源、位置、被使用的对象和文件摘要。

在 read 后打开 /app/work/originals.json 查看原材料、原始表头、PPT 版式和对象名。把当前设计写入 /app/work/design.json，用 atlas.py create。按当前原始 output_contract 对照字段；若要求专属键或嵌套结构，先用实际输出填写 /app/work/fields.json，再执行 atlas.py check --fields /app/work/fields.json。最后打开实际 PDF/PNG，并核对原生编辑对象。材料缺项用 limitations 写明受影响的结论或文件。

### 编辑原稿

original_deck 为起始 PPTX。corrections 逐项提供 page、type、object、before、after、ref。text 用可选 paragraph 及 occurrence（均从 1 起）；table 用 cell=[行,列]；chart 还需原 series 和 category，工作簿与图表须指向同一原始数；notes 使用现有备注正文。native-edits.json 列出实际修改的 Office 部件和已保存操作，图表的缓存和原工作簿中的原始数值分别核验。当任务为从零生成演示时使用下方页级计划。

### 学术汇报的页级计划

template 为题目给的 PPTX 原件，audience、slide_count、duration（秒）、pace（每分钟中文字符或英文词）与当前任务一致。pages 每项使用 headline、takeaway、script、refs；支持 layout、seconds、transition 以及 context（每项 {text,ref}）。版式用唯一名称、[母版名,版式名] 或一对从 0 起的序号。question、answer、answer_ref、limit 留在备注供答问。脚本把实际发言量和过渡纳入最短讲述时间，独立分配未指定的时间，保持总时长。

每页可设置一个 exhibit。原论文图使用 {type:"figure",path,page,bbox,caption,label}，bbox 为从左上角量取的原 PDF 点坐标 [x0,y0,x1,y1]，caption 引用同页原图注。原生表格使用 {type:"table",path,columns,rows}；原生图表使用 {type:"chart",path,category,series,rows,label}，可设置 geometry:"line"。rows 是物理行。结果包括 talk.pptx、notes.md、page-evidence.json，以及由 PPTX 实际投影导出的 PDF 和每页 PNG。
