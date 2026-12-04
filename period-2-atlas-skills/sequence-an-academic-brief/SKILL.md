---
name: sequence-an-academic-brief
description: 为给定听众、时长与页数编排学术汇报，交付可编辑演示、逐页讲稿、过渡、时间预算和证据充分的备答。
---

# 学术汇报内容组织

1. 打开 /input/case.json、task.md 和实际输入原件。记录论文问题、提交的目标对象、允许修改的范围、版心/尺寸、页数和关联的证据标准。阅读环境的 resources.yaml 并使用可用的本地工具。
2. 在技能目录运行 python3 atlas.py read，查阅 /app/work/originals.json。先明确听众听完需要作出什么判断。从条件和问题出发，用一页最强证据支持核心判断，再用边界和下一步收束。正文解释证据意义，备注负责口头衔接与答问。
3. 根据 [调用手册](METHOD.md) 为当前输入写 /app/work/design.json。运行 python3 atlas.py create，产物在 /app/output。对照真实讲稿和给定语速核验时长，把过渡计入口述，把备答写在备注。针对听众最可能追问的范围、测量或对照问题，给出有具体原始位置的回应。
4. 依据实际预览和 evidence.json 核对，必要时修正本次设计并复跑。执行 python3 atlas.py check，确认 result.json 符合原案例合同。给出实际文件名、原始位置、改动及具体局限。复核不能代替科学判断。

用 python3 example.py /tmp/任意空目录 可创建一个教学案例并贯通流程。教学资料与正式题目独立。支持 Python 3.10+，使用 jsonschema、lxml、PyMuPDF、python-pptx、openpyxl、Matplotlib 或 CairoSVG，按所用入口加载。演示预览使用 soffice/LibreOffice。其他科学格式按原任务和已安装工具处理。
