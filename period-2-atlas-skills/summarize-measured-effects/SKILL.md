---
name: summarize-measured-effects
description: 从研究设计、真实观测和结论边界生成可编辑图形摘要，支持两组实测分布、原始数据图以及有来源的定性示意。
---

# 图形摘要

1. 打开 /input/case.json、task.md 和实际输入原件。记录论文问题、提交的目标对象、允许修改的范围、版心/尺寸、页数和关联的证据标准。阅读环境的 resources.yaml 并使用可用的本地工具。
2. 在技能目录运行 python3 atlas.py read，查阅 /app/work/originals.json。从研究问题中挑出一项最值得读者记住的对照。将对象、条件、比较单位、主结果和适用范围分别定位到真实材料。以问题为标题，设计、证据、结论各保留最少必要信息。
3. 根据 [调用手册](METHOD.md) 为当前输入写 /app/work/design.json。运行 python3 atlas.py create，产物在 /app/output。若比较两个独立组，画样本点、箱线和各组有效数，计算清楚比较方向。若提供论文中的效应量，照原定义及定位展示。对无定量观测的内容使用原文支持的步骤关系。
4. 依据实际预览和 evidence.json 核对，必要时修正本次设计并复跑。执行 python3 atlas.py check，确认 result.json 符合原案例合同。给出实际文件名、原始位置、改动及具体局限。复核不能代替科学判断。

用 python3 example.py /tmp/任意空目录 可创建一个教学案例并贯通流程。教学资料与正式题目独立。支持 Python 3.10+，使用 jsonschema、lxml、PyMuPDF、python-pptx、openpyxl、Matplotlib 或 CairoSVG，按所用入口加载。演示预览使用 soffice/LibreOffice。其他科学格式按原任务和已安装工具处理。
