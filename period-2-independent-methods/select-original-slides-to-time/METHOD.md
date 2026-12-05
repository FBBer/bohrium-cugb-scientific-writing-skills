# 在时长约束下选取原幻灯片使用方法

slidechoice.py 收取 original、cards、routes、route。每张证据页要给出确切物理页、original_title、role、order、seconds、evidence 和 remarks。路线根据 required_roles、required_pages、min_pages、max_pages、max_seconds 与听众相关度进行约束选择。

## 原材料定位

原材料引用总有 file，路径相对于输入目录。JSON 用 pointer，文本用从 1 开始的 line，表格用 field 搭配 row 或唯一 where，可指定 sheet/header。PDF 用从 1 开始的 page 和原始页面坐标 box。已有 SVG 用 svg_id 和可选 attribute，PPTX 用 slide 和 shape。expect 验证完整值，quote 验证原文片段。对图像使用题型支持的原像素矩形。每项从实际源定位核对，不以文件名推断事实。

## 文件与检查

在 plan.delivery 设置 native_name、dpi、summary，按目标要求明确可编辑格式、物理尺寸、数字精度和单位。页图默认 180 dpi。可选 tiff，SVG 可选 eps。aliases 将目标文件名映射到实有文件名。对字体嵌入、ICC 或 CMYK，使用实际出版工具验证并记录结果，依题目提供需要的文件。审稿场景保留原数据和处理方法。

默认输出 result.json、原生稿、publication.pdf、page-*.png、verified-facts.json、evidence.json、audit.json。依据原 output_contract 改写 plan.delivery.result，可用 $id、$success、$native、$pdf、$previews、$evidence、$sources、$findings、$files、$limits、$page_count、$summary。将不便解析的文字合同改写到 plan.delivery.schema 后验证实际 result.json。若使用原生稿直接交付，plan.native 指相对于 work 的已保存文件，plan.evidence 为 target/source 项，plan.findings 记录实际改动。用 run.py finish 替代 build。检查来源和输出摘要后再交付。

运行依赖见 requirements.txt。生成 PDF 需要 Cairo；幻灯片渲染使用 LibreOffice。各环境安装有授权的目标字体。依赖就绪可离线运行。遇到导出失败，工作目录保留原生稿和证据以便复查。
