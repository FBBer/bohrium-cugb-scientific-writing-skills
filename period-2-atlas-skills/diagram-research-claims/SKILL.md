---
name: diagram-research-claims
description: 用源材料制作可编辑科研流程和结构示意图，核对嵌套、先后、证据和不确定关系，也能在已有 SVG 中实施指定修改。
---

# 科研示意图

1. 打开 /input/case.json、task.md 和实际输入原件。记录论文问题、提交的目标对象、允许修改的范围、版心/尺寸、页数和关联的证据标准。阅读环境的 resources.yaml 并使用可用的本地工具。
2. 在技能目录运行 python3 atlas.py read，查阅 /app/work/originals.json。从源论文、现场记录或图稿列出每个实体的原始名称、上位实体、分支入口及出口。先画需要读者比较的两条路径，确定横向阶段和纵向对象，再决定同级、从属、时序和证据的表达。
3. 根据 [调用手册](METHOD.md) 为当前输入写 /app/work/design.json。运行 python3 atlas.py create，产物在 /app/output。把成员放进所属对象的内部图层。用原始证据决定连线起点、终点和类型。检查图例包含全部实际出现的线型，再在缩略图和印刷尺寸上检查交叉与方向。
4. 依据实际预览和 evidence.json 核对，必要时修正本次设计并复跑。执行 python3 atlas.py check，确认 result.json 符合原案例合同。给出实际文件名、原始位置、改动及具体局限。复核不能代替科学判断。

用 python3 example.py /tmp/任意空目录 可创建一个教学案例并贯通流程。教学资料与正式题目独立。支持 Python 3.10+，使用 jsonschema、lxml、PyMuPDF、python-pptx、openpyxl、Matplotlib 或 CairoSVG，按所用入口加载。演示预览使用 soffice/LibreOffice。其他科学格式按原任务和已安装工具处理。
