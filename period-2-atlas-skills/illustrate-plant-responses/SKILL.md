---
name: illustrate-plant-responses
description: 依据基础植物生理和生态观察的原始资料，制作可拆分的叶片、区室和光响应图，区分定位、促进、抑制和相关证据。
---

# 生物机制图

1. 打开 /input/case.json、task.md 和实际输入原件。记录论文问题、提交的目标对象、允许修改的范围、版心/尺寸、页数和关联的证据标准。阅读环境的 resources.yaml 并使用可用的本地工具。
2. 在技能目录运行 python3 atlas.py read，查阅 /app/work/originals.json。先定位到给定的植物原始研究、图注或原始观察表，记录物种、组织、细胞、区室和观察条件。同一实体的不同状态分别标注。将每一条科学断言写成主语、关系、宾语和可复核的来源。
3. 根据 [调用手册](METHOD.md) 为当前输入写 /app/work/design.json。运行 python3 atlas.py create，产物在 /app/output。实线、虚线、平头和无向连线的含义分别核对。证据限于共现时用 association 或 evidence；需要表示未验证解释时用 possible 并注范围。组装的图元用于常规基础植物学和生态教学。
4. 依据实际预览和 evidence.json 核对，必要时修正本次设计并复跑。执行 python3 atlas.py check，确认 result.json 符合原案例合同。给出实际文件名、原始位置、改动及具体局限。复核不能代替科学判断。

用 python3 example.py /tmp/任意空目录 可创建一个教学案例并贯通流程。教学资料与正式题目独立。支持 Python 3.10+，使用 jsonschema、lxml、PyMuPDF、python-pptx、openpyxl、Matplotlib 或 CairoSVG，按所用入口加载。演示预览使用 soffice/LibreOffice。其他科学格式按原任务和已安装工具处理。
