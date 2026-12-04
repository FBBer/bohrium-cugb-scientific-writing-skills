# 实验装置与技术路线图运行手册

### 实际材料与合同

用 path 相对于原始案例目录。文本证据 {path,line,through,quote}，行号从 1 起，through 可省略。PDF 用 {path,page,block,quote}，page 是物理页码从 1 起，block 可省，短语必须在该页或块唯一。表格用 {path,sheet,header,row,column}。JSON 用 {path,pointer}，pointer 遵从 RFC 6901。每次运行在 evidence.json 保留来源、位置、被使用的对象和文件摘要。

在 read 后打开 /app/work/originals.json 查看原材料、原始表头、PPT 版式和对象名。把当前设计写入 /app/work/design.json，用 atlas.py create。按当前原始 output_contract 对照字段；若要求专属键或嵌套结构，先用实际输出填写 /app/work/fields.json，再执行 atlas.py check --fields /app/work/fields.json。最后打开实际 PDF/PNG，并核对原生编辑对象。材料缺项用 limitations 写明受影响的结论或文件。

### 关系图与装置

指定 title、columns（阶段名）以及可选的 lanes（行分区）。items 含 key、label、col、lane、ref，col 和 lane 从 1 起。每个外层对象占一格。需要真实嵌套时用 members，每项含 key、label、ref；连接可以直接定位成员。可在节点补充 detail 或设备 symbol，选择 emitter、lens、detector、gauge、tank、pump、controller。使用 section {ref, markers} 可在植物细胞剖面画出材料支持的观测位置，markers 每项为单个图元的归一化 x、y 与旋角；正文要注明示意符号与观测数量的关系。connections 使用 source、target、kind、ref。可选步骤 steps 的字段是 order、label、ref。caption 若需要则传入 {text,ref}。用 size_mm 和 dpi 指定成图尺寸。

sequence 表示步骤，increase 和 decrease 表示有证据支持的正负调控，binding、association 与 evidence 表示无向关系，possible 表示推测，transport、sample、signal 及 return 表示装置中的不同线路。自定义名写入 legend。对象、边和步骤也能直接读列名一致的 CSV/XLSX，用 {path,sheet,header} 选择原表。形状、连线和文字在输出的 plate.svg 中可编辑，diagram-index.json 可追到对应标识。

### 保留源图的局部编辑

已有 SVG 可用 edit_svg 指向 {path,operations}。逐项给出 id、attribute、before、after、ref。改字用 attribute:"text"，保留 tspan 字形跨度。填色、线宽、字号、箭头、位置可修改原对象的相应属性。需要变化的数据图用来源数值重新绘制并复核坐标。输出 changes.json 提供局部差异。
