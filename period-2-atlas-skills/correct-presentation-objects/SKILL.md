---
name: correct-presentation-objects
description: 按修改依据精确编辑现有 PPTX 的段落、原生表格、图表、工作簿及讲稿，也能在给定模板中重新组织幻灯片。
---

# 学术 PPT 编辑

1. 打开 /input/case.json、task.md 和实际输入原件。记录论文问题、提交的目标对象、允许修改的范围、版心/尺寸、页数和关联的证据标准。阅读环境的 resources.yaml 并使用可用的本地工具。
2. 在技能目录运行 python3 atlas.py read，查阅 /app/work/originals.json。先打开真实起始演示。列出每项修改授权的页、对象 ID、原文、替换值和依据。对重复短语指定段号或出现次数。更新原生图表时须检查缓存和正确工作簿格。
3. 根据 [调用手册](METHOD.md) 为当前输入写 /app/work/design.json。运行 python3 atlas.py create，产物在 /app/output。按包内差异逐项检查编辑范围，保留文字样式、注释、原始图表和嵌入工作簿。打开实际结果与源稿逐页查看指定位置；涉及负值时核对投影中的零线和柱方向。
4. 依据实际预览和 evidence.json 核对，必要时修正本次设计并复跑。执行 python3 atlas.py check，确认 result.json 符合原案例合同。给出实际文件名、原始位置、改动及具体局限。复核不能代替科学判断。

用 python3 example.py /tmp/任意空目录 可创建一个教学案例并贯通流程。教学资料与正式题目独立。支持 Python 3.10+，使用 jsonschema、lxml、PyMuPDF、python-pptx、openpyxl、Matplotlib 或 CairoSVG，按所用入口加载。演示预览使用 soffice/LibreOffice。其他科学格式按原任务和已安装工具处理。
