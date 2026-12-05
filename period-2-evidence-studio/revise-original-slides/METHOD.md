# 使用方法

优先从实际原稿的页、图表、单元格和备注定位改动。把同一事实在标题、图表缓存、工作簿、表格及讲稿中的副本列齐。

original 指源 PPTX；edits 的 slide 从 1 开始，shape 用真实 id 或唯一名称。text/notes 使用 old、new，可跨格式片段。cell 使用一基行列；chart 使用原系列名和类目并同步 Excel 内嵌数据。对每一项指定纠正依据。要从科研材料生成新稿可改用 pages 模式，保留题定模板、可编辑对象和备注。组合图、外部工作簿或新型对象在原稿上直接编辑，留下逐对象差异。

## 取证与交付

先在原件上确认每条关键主张。PDF 可引用 file、物理 page 与 block，或以 PDF 点为单位的 box。表格可引用 file、sheet、cell，或 row、column 和 header，原始行从 1 开始。文本用 line，JSON 用 pointer，SVG 用 svg_id，PPTX 用 slide、shape，Word 原文用 paragraph，图像用 image_size 或 image_box。来源可配 quote 或 expect，程序会回读并比较。原始数据的出处、量纲和条件仍须由作者判断。

优先采用既有模板和原稿格式。为特殊案例制作了 PPTX 后，可以在 /app/work 写 delivery.json，其 native 指同目录内的真实文件，evidence 列表的每条记录需包含 object、role、source。changes 记下对象、修改前后或生成依据。运行 python casework.py finish --spec /app/work/delivery.json，再运行 python casework.py check。需要附带局部放大图时从原始 PDF 或图像裁切并校对解读。

## 适配题面字段

默认结果包含 case_id、status、main_result、artifacts、sources、uncertainty 和 change_records。原题若有不同或更多字段，直接在 plan.delivery.result 或 delivery.json 的 result 中按原合同写全。可以用 @case、@native、@pdf、@png、@sources、@changes、@limits、@summary、@status、@files、@pages 嵌入实际值。用 name 指定主产物名，aliases 把题定预览名称对应到已有 preview.pdf 或 preview-01.png。纯文字合同可翻译为等价 JSON Schema，通过 --schema 路径在 build/check 两步验证。不得声明尚未写出的文件。

export.dpi 控制最终 PNG 分辨率。export.extra_formats 可按要求加入 tiff、jpeg，SVG 另支持 eps。原始 SVG 决定物理尺寸与页面比例。预检打印尺寸、字体与色盲可辨性；若需要特定图像模式、无损格式或嵌字字体，按原题导出后打开复核。PPTX 的逐页预览使用 LibreOffice，SVG 使用 CairoSVG，PDF 光栅化使用 PyMuPDF。若某项导出无法实际完成，仍保存可编辑文件并列明局限。

## 复核

回读未要求修改的页和资源哈希，分别读出缓存中的数值与内嵌表，最后对照渲染看符号、负值柱、日期、单位与换行。模板和讲稿的需求同样属于交付内容。

在相同原件、输出尺寸和限制下保留一份独立参照，核对同一个科学对象的值、来源与呈现。记录观察到的具体差异、文件和页数。只有组织方对照运行所得结果可说明实际评测增益。
