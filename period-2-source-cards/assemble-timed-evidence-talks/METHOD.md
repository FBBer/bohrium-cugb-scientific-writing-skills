# 学术汇报内容组织使用方法

talk.py 读取 tracks、pages 与 track。本地示例含长短两条路径。compose 根据原生母版版式生成，可插入真实可编辑图表、表格或有图注的原图。sequence-original 使用已有 PPTX 的确切页号重新排列，保留所选页的形状树、原备注及图表。源页和论据按页落入 evidence.json；讲者备注含累计起止时间。

sequence-original 模式下每个保留页面填写确切的 original_slide、claim、source、notes 和秒数；核对页码、原图、原备注与新页序。自制部分使用模板的版式名或 [master_index,layout_index]。视觉组件可选 chart、table、reading、pdf，分别记录数据行、表格列、读数来源或原图号。改述原页主张时提供 original_title 或 original_anchor；跨页论据可在定位内标记 role 为 cross-reference。保留原公式、图例、引用号，必要时新增有来源的备用页。

每个证据定位均含 file。JSON 用 pointer，文本用从 1 开始的 line，表格用 column 配 row 或唯一 where 字段，工作簿可指定 sheet 和 header。PDF 用物理 page 配 block 或原坐标 box，位图用 pixels，原始 SVG 用 svg 对象 ID，PPTX 用 slide 和 shape。可加入 expect 或 quote 比对所读内容。选择事实所在的最小可复核位置。材料或版本冲突时列出两处来源并限制结论。

在 delivery 中设置 native_name、dpi、summary。文件别名写为 aliases 的目标文件名到原生成名的对应表。可选 additional_formats 支持 tiff 和 SVG 的 eps，像素尺寸由真实物理页面与 DPI 决定。CMYK、特定 ICC、字体嵌入或无障碍要求按题目通过可用的色彩管理、字体或 PDF 检查工具验证，记录实际检测的值。不要把屏幕 RGB 命名为 CMYK。

delivery.result 可按原题改写全部 JSON 字段，使用 $id、$native、$pdf、$png、$sources、$changes、$pages、$files、$limits、$summary、$status 替换为本案真实结果。字段类型、大小写和嵌套应服从原始 output_contract；文字合同在 delivery.schema 中写成等效 JSON Schema 后核验。报告同时保留 originals.json、objects.json、evidence.json、render.json、files.json。源材料补充后从同一计划重建，重新导出并检查。

当附带的参数化构图与案例不符，按原题在 /app/work 自行制作合适的可编辑原生稿，写计划 native（相对于 work 的文件名）、verified_changes、evidence（每项含 target、source、role）和 delivery，用 run.py finish 加原参数导出并核验。继续追踪每个对象的原始证据。检查实际 PDF/PNG，重点打开最长标签、最密面板或最后一页。最终成品需能独立阅读和继续编辑。

用另一组时长、原生 4:3 或 16:9 模板、重新安排原页的场景检验。依次打开 PPTX、备注和 PDF，每页核对标题、引用、图表数字和版式。时长要用实际计划之和；需现场语速时单独试讲并说明。

安装 Python 3.10 或更高版本及 requirements.txt。图稿 PDF 使用 Cairo 系统库；幻灯片渲染需要 LibreOffice。中文需安装适合当前字形的字体。资料与依赖就绪后可离线运行。
