# 使用方法

从论文做一张页级映射，串起问题、方法、核心结果、限制。先看 PDF 正文、图、图注与模板实页，再决定页数。

pages 各有 claim、source、body、notes 和真实 layout 名称或 [master,layout]。visual.kind 为 paper-figure 时，用物理页和完整坐标裁出原图，并另列 caption_source。table 可用原单元格作为可编辑表值。无图页可以在 details 放少量独立证据：value、label、rect、source。在备注中说明怎么读图和不能推到哪里。若论文是扫描件，用原页定位，肉眼读取；复杂公式另做原生对象。

## 取证与交付

先在原件上确认每条关键主张。PDF 可引用 file、物理 page 与 block，或以 PDF 点为单位的 box。表格可引用 file、sheet、cell，或 row、column 和 header，原始行从 1 开始。文本用 line，JSON 用 pointer，SVG 用 svg_id，PPTX 用 slide、shape，Word 原文用 paragraph，图像用 image_size 或 image_box。来源可配 quote 或 expect，程序会回读并比较。原始数据的出处、量纲和条件仍须由作者判断。

优先采用既有模板和原稿格式。为特殊案例制作了 PPTX 后，可以在 /app/work 写 delivery.json，其 native 指同目录内的真实文件，evidence 列表的每条记录需包含 object、role、source。changes 记下对象、修改前后或生成依据。运行 python casework.py finish --spec /app/work/delivery.json，再运行 python casework.py check。需要附带局部放大图时从原始 PDF 或图像裁切并校对解读。

## 适配题面字段

默认结果包含 case_id、status、main_result、artifacts、sources、uncertainty 和 change_records。原题若有不同或更多字段，直接在 plan.delivery.result 或 delivery.json 的 result 中按原合同写全。可以用 @case、@native、@pdf、@png、@sources、@changes、@limits、@summary、@status、@files、@pages 嵌入实际值。用 name 指定主产物名，aliases 把题定预览名称对应到已有 preview.pdf 或 preview-01.png。纯文字合同可翻译为等价 JSON Schema，通过 --schema 路径在 build/check 两步验证。不得声明尚未写出的文件。

export.dpi 控制最终 PNG 分辨率。export.extra_formats 可按要求加入 tiff、jpeg，SVG 另支持 eps。原始 SVG 决定物理尺寸与页面比例。预检打印尺寸、字体与色盲可辨性；若需要特定图像模式、无损格式或嵌字字体，按原题导出后打开复核。PPTX 的逐页预览使用 LibreOffice，SVG 使用 CairoSVG，PDF 光栅化使用 PyMuPDF。若某项导出无法实际完成，仍保存可编辑文件并列明局限。

## 复核

按原页检查标签、图号和每页的结论；同一图的结果与局限应能区分。打开 PPTX 检查母版和备注，核验 PDF 页数，逐页查看真实导出。

在相同原件、输出尺寸和限制下保留一份独立参照，核对同一个科学对象的值、来源与呈现。记录观察到的具体差异、文件和页数。只有组织方对照运行所得结果可说明实际评测增益。
