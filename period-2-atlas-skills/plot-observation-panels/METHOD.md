# 科研数据图表运行手册

### 实际材料与合同

用 path 相对于原始案例目录。文本证据 {path,line,through,quote}，行号从 1 起，through 可省略。PDF 用 {path,page,block,quote}，page 是物理页码从 1 起，block 可省，短语必须在该页或块唯一。表格用 {path,sheet,header,row,column}。JSON 用 {path,pointer}，pointer 遵从 RFC 6901。每次运行在 evidence.json 保留来源、位置、被使用的对象和文件摘要。

在 read 后打开 /app/work/originals.json 查看原材料、原始表头、PPT 版式和对象名。把当前设计写入 /app/work/design.json，用 atlas.py create。按当前原始 output_contract 对照字段；若要求专属键或嵌套结构，先用实际输出填写 /app/work/fields.json，再执行 atlas.py check --fields /app/work/fields.json。最后打开实际 PDF/PNG，并核对原生编辑对象。材料缺项用 limitations 写明受影响的结论或文件。

### 观测和数值图

设 measurements 为 {path,kind,x,y,x_label,y_label,unit}，按实际工作表补充 sheet、header 和所选物理 rows。kind 支持 distribution、heatmap、scatter、line、bar。distribution 的 x 是分组字段、y 是实测值，groups 可规定真实组别的顺序。箱体显示四分位，须端采用 1.5 IQR 内的最远观察值，叠加所有有效原始点。记录组内 n 与缺测。heatmap 的 x、y 均为坐标字段，value 是原始数值字段，value_label 指明量纲。scatter 可设置 marginal 及 bins，给出同一批完整观测的边际分布。折线和柱图可设置 group、numerical_x、原始误差列 error 和 error_definition、坐标范围 ylim。没有来源支持的误差或显著性标记不补画。

数值来自原 PDF、文本、JSON 的情况可在 measurements.observations 写入 {values,refs}，每行绑定原文位置。也可用预装工具按案例要求实现其他指定图型，保持可重建的绘图来源。observations.json 保留原始行和实际复算值。

### 保留源图的局部编辑

已有 SVG 可用 edit_svg 指向 {path,operations}。逐项给出 id、attribute、before、after、ref。改字用 attribute:"text"，保留 tspan 字形跨度。填色、线宽、字号、箭头、位置可修改原对象的相应属性。需要变化的数据图用来源数值重新绘制并复核坐标。输出 changes.json 提供局部差异。
