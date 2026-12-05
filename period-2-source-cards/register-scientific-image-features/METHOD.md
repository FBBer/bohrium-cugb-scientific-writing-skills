# 科研示意图生成与编辑使用方法

输入为显微图、野外剖面或其他实测图像时，使用 registration.py。features[].source 引用原记录的 points、kind 和 label；记录另有 id 时与 source_id 或 id 核对。anchor 是从零起的原图顶点序号。如果材料另有锚点位置，填 anchor_source 指向那个坐标。像素裁切的右、下边界排除，标定允许使用同一张全图内视野以外的标准段。

对于原生 SVG 的定点修改，plan 指定 mode 为 edit-svg，original 为原文件名，edits 的每项包含 id、old、new、source。属性修改另给 attr；例如改一条线的 stroke 或改时间点标签。只修改原文件里唯一匹配的旧值，重新打开，比较相邻未改对象和原样式。不支持的混合内容应手工处理后用 finish 校验。

每个证据定位均含 file。JSON 用 pointer，文本用从 1 开始的 line，表格用 column 配 row 或唯一 where 字段，工作簿可指定 sheet 和 header。PDF 用物理 page 配 block 或原坐标 box，位图用 pixels，原始 SVG 用 svg 对象 ID，PPTX 用 slide 和 shape。可加入 expect 或 quote 比对所读内容。选择事实所在的最小可复核位置。材料或版本冲突时列出两处来源并限制结论。

在 delivery 中设置 native_name、dpi、summary。文件别名写为 aliases 的目标文件名到原生成名的对应表。可选 additional_formats 支持 tiff 和 SVG 的 eps，像素尺寸由真实物理页面与 DPI 决定。CMYK、特定 ICC、字体嵌入或无障碍要求按题目通过可用的色彩管理、字体或 PDF 检查工具验证，记录实际检测的值。不要把屏幕 RGB 命名为 CMYK。

delivery.result 可按原题改写全部 JSON 字段，使用 $id、$native、$pdf、$png、$sources、$changes、$pages、$files、$limits、$summary、$status 替换为本案真实结果。字段类型、大小写和嵌套应服从原始 output_contract；文字合同在 delivery.schema 中写成等效 JSON Schema 后核验。报告同时保留 originals.json、objects.json、evidence.json、render.json、files.json。源材料补充后从同一计划重建，重新导出并检查。

当附带的参数化构图与案例不符，按原题在 /app/work 自行制作合适的可编辑原生稿，写计划 native（相对于 work 的文件名）、verified_changes、evidence（每项含 target、source、role）和 delivery，用 run.py finish 加原参数导出并核验。继续追踪每个对象的原始证据。检查实际 PDF/PNG，重点打开最长标签、最密面板或最后一页。最终成品需能独立阅读和继续编辑。

由原始像素 p、裁切原点 o、缩放 s 与居中留白 m 得到位置 m+s(p−o)。用第二个已知点检查 x、y 两方向。比例尺显示长度等于目标物理长度乘缩放再除以每源像素的长度。在另一种宽高比、非零裁切原点和物理宽度下分别看一次。

安装 Python 3.10 或更高版本及 requirements.txt。图稿 PDF 使用 Cairo 系统库；幻灯片渲染需要 LibreOffice。中文需安装适合当前字形的字体。资料与依赖就绪后可离线运行。
