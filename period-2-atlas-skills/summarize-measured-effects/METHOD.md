# 图形摘要运行手册

### 实际材料与合同

用 path 相对于原始案例目录。文本证据 {path,line,through,quote}，行号从 1 起，through 可省略。PDF 用 {path,page,block,quote}，page 是物理页码从 1 起，block 可省，短语必须在该页或块唯一。表格用 {path,sheet,header,row,column}。JSON 用 {path,pointer}，pointer 遵从 RFC 6901。每次运行在 evidence.json 保留来源、位置、被使用的对象和文件摘要。

在 read 后打开 /app/work/originals.json 查看原材料、原始表头、PPT 版式和对象名。把当前设计写入 /app/work/design.json，用 atlas.py create。按当前原始 output_contract 对照字段；若要求专属键或嵌套结构，先用实际输出填写 /app/work/fields.json，再执行 atlas.py check --fields /app/work/fields.json。最后打开实际 PDF/PNG，并核对原生编辑对象。材料缺项用 limitations 写明受影响的结论或文件。

### 关系图与装置

指定 title、columns（阶段名）以及可选的 lanes（行分区）。items 含 key、label、col、lane、ref，col 和 lane 从 1 起。每个外层对象占一格。需要真实嵌套时用 members，每项含 key、label、ref；连接可以直接定位成员。可在节点补充 detail 或设备 symbol，选择 emitter、lens、detector、gauge、tank、pump、controller。使用 section {ref, markers} 可在植物细胞剖面画出材料支持的观测位置，markers 每项为单个图元的归一化 x、y 与旋角；正文要注明示意符号与观测数量的关系。connections 使用 source、target、kind、ref。可选步骤 steps 的字段是 order、label、ref。caption 若需要则传入 {text,ref}。用 size_mm 和 dpi 指定成图尺寸。

sequence 表示步骤，increase 和 decrease 表示有证据支持的正负调控，binding、association 与 evidence 表示无向关系，possible 表示推测，transport、sample、signal 及 return 表示装置中的不同线路。自定义名写入 legend。对象、边和步骤也能直接读列名一致的 CSV/XLSX，用 {path,sheet,header} 选择原表。形状、连线和文字在输出的 plate.svg 中可编辑，diagram-index.json 可追到对应标识。

### 观测和数值图

设 measurements 为 {path,kind,x,y,x_label,y_label,unit}，按实际工作表补充 sheet、header 和所选物理 rows。kind 支持 distribution、heatmap、scatter、line、bar。distribution 的 x 是分组字段、y 是实测值，groups 可规定真实组别的顺序。箱体显示四分位，须端采用 1.5 IQR 内的最远观察值，叠加所有有效原始点。记录组内 n 与缺测。heatmap 的 x、y 均为坐标字段，value 是原始数值字段，value_label 指明量纲。scatter 可设置 marginal 及 bins，给出同一批完整观测的边际分布。折线和柱图可设置 group、numerical_x、原始误差列 error 和 error_definition、坐标范围 ylim。没有来源支持的误差或显著性标记不补画。

数值来自原 PDF、文本、JSON 的情况可在 measurements.observations 写入 {values,refs}，每行绑定原文位置。也可用预装工具按案例要求实现其他指定图型，保持可重建的绘图来源。observations.json 保留原始行和实际复算值。

### 图形摘要的科学内容

有实测数据时，study 与 scope 各含 text、ref 和可选 label。两组分布可以直接复算第二组相对第一组的中位数差；另有研究结论时用 finding {text,ref} 和 result_label 绑定实际报告的指标。只给定定性机制时使用分栏关系图和结论范围。

### 保留源图的局部编辑

已有 SVG 可用 edit_svg 指向 {path,operations}。逐项给出 id、attribute、before、after、ref。改字用 attribute:"text"，保留 tspan 字形跨度。填色、线宽、字号、箭头、位置可修改原对象的相应属性。需要变化的数据图用来源数值重新绘制并复核坐标。输出 changes.json 提供局部差异。
