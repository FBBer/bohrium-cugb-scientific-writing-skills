---
name: translate-paper-into-slides
description: 用原论文与模板制作可讲解的学术 PPT，保留物理页码、真实图表、逐页出处、可编辑对象和讲稿。
---

# 论文转学术 PPT

1. 打开 /input/case.json、task.md 和实际输入原件。记录论文问题、提交的目标对象、允许修改的范围、版心/尺寸、页数和关联的证据标准。阅读环境的 resources.yaml 并使用可用的本地工具。
2. 在技能目录运行 python3 atlas.py read，查阅 /app/work/originals.json。从论文核心贡献写出一条讲述主线，选择最能支撑各页主张的真实图、表或方法段。核对图注、表头和适用范围，再在实际模板的版式中落页。
3. 根据 [调用手册](METHOD.md) 为当前输入写 /app/work/design.json。运行 python3 atlas.py create，产物在 /app/output。原图用真实 PDF 页与合法裁切矩形。可用原表时使用原生图表或表格。交付前验证原稿、投影 PDF 与备注中的数值、单位、图号及页码一致。
4. 依据实际预览和 evidence.json 核对，必要时修正本次设计并复跑。执行 python3 atlas.py check，确认 result.json 符合原案例合同。给出实际文件名、原始位置、改动及具体局限。复核不能代替科学判断。

用 python3 example.py /tmp/任意空目录 可创建一个教学案例并贯通流程。教学资料与正式题目独立。支持 Python 3.10+，使用 jsonschema、lxml、PyMuPDF、python-pptx、openpyxl、Matplotlib 或 CairoSVG，按所用入口加载。演示预览使用 soffice/LibreOffice。其他科学格式按原任务和已安装工具处理。
