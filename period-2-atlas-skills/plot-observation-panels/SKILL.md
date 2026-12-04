---
name: plot-observation-panels
description: 将原始表、论文中的数值或编辑请求转成可核验科研图表，支持观测分布、边际分布、热图、折线、柱形和编辑原 SVG。
---

# 科研数据图表

1. 打开 /input/case.json、task.md 和实际输入原件。记录论文问题、提交的目标对象、允许修改的范围、版心/尺寸、页数和关联的证据标准。阅读环境的 resources.yaml 并使用可用的本地工具。
2. 在技能目录运行 python3 atlas.py read，查阅 /app/work/originals.json。先按测量单位判断观测粒度、时间尺度、分组和缺测标记。要看两个变量的联合结构，保留每一个原始观测点；要看分类间的分布，保留个体值、四分位和每组有效数。
3. 根据 [调用手册](METHOD.md) 为当前输入写 /app/work/design.json。运行 python3 atlas.py create，产物在 /app/output。误差类型用源材料定义。检查缺测折线断点、柱形零线、热图的零和空格、图例、量纲与范围。极值、零值和至少一个中间值同时反查到原表。
4. 依据实际预览和 evidence.json 核对，必要时修正本次设计并复跑。执行 python3 atlas.py check，确认 result.json 符合原案例合同。给出实际文件名、原始位置、改动及具体局限。复核不能代替科学判断。

用 python3 example.py /tmp/任意空目录 可创建一个教学案例并贯通流程。教学资料与正式题目独立。支持 Python 3.10+，使用 jsonschema、lxml、PyMuPDF、python-pptx、openpyxl、Matplotlib 或 CairoSVG，按所用入口加载。演示预览使用 soffice/LibreOffice。其他科学格式按原任务和已安装工具处理。
