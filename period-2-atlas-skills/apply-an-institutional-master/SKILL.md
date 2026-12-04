---
name: apply-an-institutional-master
description: 将给定学术 PPT 放入目标院系或会议的实际母版，处理长宽比、占位符与版心，保留科学图表、备注和工作簿。
---

# 学术 PPT 模板适配

1. 打开 /input/case.json、task.md 和实际输入原件。记录论文问题、提交的目标对象、允许修改的范围、版心/尺寸、页数和关联的证据标准。阅读环境的 resources.yaml 并使用可用的本地工具。
2. 在技能目录运行 python3 atlas.py read，查阅 /app/work/originals.json。从目标文件打开主题和所有母版。逐页盘点原稿的原生对象、占位符、尺寸及备注。将每张源页映射到目标的具体版式，按原始比例安放浮动图表，将标题交给目标占位符。
3. 根据 [调用手册](METHOD.md) 为当前输入写 /app/work/design.json。运行 python3 atlas.py create，产物在 /app/output。从结果包重新核对每页版式关系和目标尺寸类型。打开图表工作簿和表格检查编辑性，按文稿核对备注。跨宽高比时尤其注意目标标题、页脚和正文可用区。
4. 依据实际预览和 evidence.json 核对，必要时修正本次设计并复跑。执行 python3 atlas.py check，确认 result.json 符合原案例合同。给出实际文件名、原始位置、改动及具体局限。复核不能代替科学判断。

用 python3 example.py /tmp/任意空目录 可创建一个教学案例并贯通流程。教学资料与正式题目独立。支持 Python 3.10+，使用 jsonschema、lxml、PyMuPDF、python-pptx、openpyxl、Matplotlib 或 CairoSVG，按所用入口加载。演示预览使用 soffice/LibreOffice。其他科学格式按原任务和已安装工具处理。
