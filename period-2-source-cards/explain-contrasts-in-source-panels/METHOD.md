# 图形摘要使用方法

abstract_panels.py 接受 1 到 4 组按源列配对的观测，在统一坐标域展示原始点。每组 x/y、筛选和单位单独核对，回归线只在该组原始 x 范围内绘制。需要从已有论文抽取时，paper_figure.source 指定 PDF 的物理页加 box 或原图 pixels，caption_source 单列原图题位置。story[].metric 可将实际计算的值写入正文。

对于原生 SVG 的定点修改，plan 指定 mode 为 edit-svg，original 为原文件名，edits 的每项包含 id、old、new、source。属性修改另给 attr；例如改一条线的 stroke 或改时间点标签。只修改原文件里唯一匹配的旧值，重新打开，比较相邻未改对象和原样式。不支持的混合内容应手工处理后用 finish 校验。

每个证据定位均含 file。JSON 用 pointer，文本用从 1 开始的 line，表格用 column 配 row 或唯一 where 字段，工作簿可指定 sheet 和 header。PDF 用物理 page 配 block 或原坐标 box，位图用 pixels，原始 SVG 用 svg 对象 ID，PPTX 用 slide 和 shape。可加入 expect 或 quote 比对所读内容。选择事实所在的最小可复核位置。材料或版本冲突时列出两处来源并限制结论。

在 delivery 中设置 native_name、dpi、summary。文件别名写为 aliases 的目标文件名到原生成名的对应表。可选 additional_formats 支持 tiff 和 SVG 的 eps，像素尺寸由真实物理页面与 DPI 决定。CMYK、特定 ICC、字体嵌入或无障碍要求按题目通过可用的色彩管理、字体或 PDF 检查工具验证，记录实际检测的值。不要把屏幕 RGB 命名为 CMYK。

delivery.result 可按原题改写全部 JSON 字段，使用 $id、$native、$pdf、$png、$sources、$changes、$pages、$files、$limits、$summary、$status 替换为本案真实结果。字段类型、大小写和嵌套应服从原始 output_contract；文字合同在 delivery.schema 中写成等效 JSON Schema 后核验。报告同时保留 originals.json、objects.json、evidence.json、render.json、files.json。源材料补充后从同一计划重建，重新导出并检查。

当附带的参数化构图与案例不符，按原题在 /app/work 自行制作合适的可编辑原生稿，写计划 native（相对于 work 的文件名）、verified_changes、evidence（每项含 target、source、role）和 delivery，用 run.py finish 加原参数导出并核验。继续追踪每个对象的原始证据。检查实际 PDF/PNG，重点打开最长标签、最密面板或最后一页。最终成品需能独立阅读和继续编辑。

先读图外侧文字，再遮住文字读四组点云。复算一组回归系数和每个样本数；检查非线性、离群点、杠杆点及各自足以支持的判断。斜率接近不能表述成完全相同。原图裁切须保留坐标、图例、单位与许可要求。

安装 Python 3.10 或更高版本及 requirements.txt。图稿 PDF 使用 Cairo 系统库；幻灯片渲染需要 LibreOffice。中文需安装适合当前字形的字体。资料与依赖就绪后可离线运行。
