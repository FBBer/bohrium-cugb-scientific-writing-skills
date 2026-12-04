---
name: draw-instrument-circuits
description: 从给定的学术装置与技术路线重建可编辑的设备、接口、物料或信号方向、支路和步骤，并核验物理图宽与顺序。
---

# 实验装置与技术路线图

1. 打开 /input/case.json、task.md 和实际输入原件。记录论文问题、提交的目标对象、允许修改的范围、版心/尺寸、页数和关联的证据标准。阅读环境的 resources.yaml 并使用可用的本地工具。
2. 在技能目录运行 python3 atlas.py read，查阅 /app/work/originals.json。先核对装置清单、介质来源、输入输出端及步骤原文。把连续装置、传感器、采集端分开标记；跨区回路从空白通道返回端口。量纲与标注直接取材料。
3. 根据 [调用手册](METHOD.md) 为当前输入写 /app/work/design.json。运行 python3 atlas.py create，产物在 /app/output。沿主路、取样支路和记录信号各追踪一次，核验起点与落点。把每个实际操作按原文编号排列，完成后逐项反查。依据成品图宽检验线宽、图例和符号可辨性。
4. 依据实际预览和 evidence.json 核对，必要时修正本次设计并复跑。执行 python3 atlas.py check，确认 result.json 符合原案例合同。给出实际文件名、原始位置、改动及具体局限。复核不能代替科学判断。

用 python3 example.py /tmp/任意空目录 可创建一个教学案例并贯通流程。教学资料与正式题目独立。支持 Python 3.10+，使用 jsonschema、lxml、PyMuPDF、python-pptx、openpyxl、Matplotlib 或 CairoSVG，按所用入口加载。演示预览使用 soffice/LibreOffice。其他科学格式按原任务和已安装工具处理。
