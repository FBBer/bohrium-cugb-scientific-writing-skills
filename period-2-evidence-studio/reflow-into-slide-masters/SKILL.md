---
name: reflow-into-slide-masters
description: Reflow academic PowerPoint presentations into supplied slide masters and layouts while retaining editable charts, embedded workbooks, actual images, theme placeholders, notes and target page size.
---

# 学术 PPT 模板与格式适配

先打开目标模板，核验母版数量、重名版式、占位符、页面比例和留白。逐页建立原对象到目标位置的对应。

1. 读取 /input/case.json 与实际 task.md。抄出 case_id、约束、输出路径和 output_contract 的每个键及类型。运行 python make.py inspect，打开 /app/work/inventory.json 中列出的原件；题名与文件名不能代替证据。
2. 为本案例写 /app/work/plan.json。template 指真正目标 PPTX，original 指内容原稿。pages 使用 source_slide、layout 和 map；map 按原对象名称或 id 指定目标 slot，或给 [x,y,w,h] 比例坐标。文字继承目标样式，保留行内强调、手动换行和外链。图片等比例放入指定区域。原生图表和工作簿、表格、媒体、备注继续可编辑。显式列出省略对象；动画、复杂组合、动态域及内部跳转需对照原稿另行修复并实测。 参见 METHOD.md 里的来源写法和原生文件交付方式。
3. 运行 python make.py build 再运行 python make.py check。每个命令从本技能目录启动，可用 --input、--out、--plan 指定其他路径。题面给定的文件名、格式、页数和单位具有优先权。
4. 核验幻灯片尺寸、每页目标 slideLayout 和母版关系。校对文本断行、图表类目、原照片长宽比和裁剪、表格纵横网格、讲稿。把成品打开或导出查看，尤其检查窄占位符和页边。 修正发现的问题，再打开最终导出图核验。记录真实改动、来源、尚未确认的内容与文件名，原生 PPTX、渲染图和 result.json 一同放入 /app/output。

有既有素材时先编辑指定原件。若本例使用特殊结构、当前辅助程序不能完整处理，可直接用原生编辑工具实现并借助 casework.py finish 交付。尽早保存已完成的可编辑工作，按当前事实标记完成状态。预算按实际题面安排，优先保证核心产物可打开、可复核。

离线教学样例可以用 python example.py /tmp/new-example 在空目录重做。example/plan.json 展示可执行参数，CHECKS.md 记录独立材料上的本地检验。
