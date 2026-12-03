---
name: process-evidence-abstract
description: 用真实流程与原始数据在一页生成两个可编辑分面，保留流程节点和实测范围的材料定位。
---

# 流程与实测摘要

用真实流程与原始数据在一页生成两个可编辑分面，保留流程节点和实测范围的材料定位。

默认输入在 /input，工作区在 /app/work，交付在 /app/output。先读 task.md 与 case.json 的输出契约。以实际文件和实际证据制作可编辑产物。

~~~sh
python3 run.py inspect
python3 run.py draft --edges steps.tsv --source original.csv --x year --y measurement --unit ppm
python3 run.py build
python3 run.py finish
~~~

关系表描述处理步骤，观测表提供真正用于绘图的数据。具有唯一线性次序的步骤纵向排列。两份原始材料分别在 panel-sources.json 留下证据。

交付时打开可编辑件与渲染页。按本案先写明实际发现或修订，再给支持的数值、位置与产物。若有附加输出契约，在 finish 用 --fields 指向由本次材料得到的字段。

[接口与依赖](METHOD.md) · [本地实测](CHECKS.md) · [公开预览](https://github.com/FBBer/bohrium-cugb-scientific-writing-skills/tree/cugb-p2-six-methods-20261203/period-2-six-previews)
