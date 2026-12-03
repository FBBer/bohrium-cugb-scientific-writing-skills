---
name: parallel-schematic
description: 从有向关系表识别同步输入、并行阶段与汇合，用真实边方向排列可编辑科研示意图。
---

# 并行与汇合布局

从有向关系表识别同步输入、并行阶段与汇合，用真实边方向排列可编辑科研示意图。

默认输入在 /input，工作区在 /app/work，交付在 /app/output。先读 task.md 与 case.json 的输出契约。以实际文件和实际证据制作可编辑产物。

~~~sh
python3 run.py inspect
python3 run.py draft --source edges.tsv
python3 run.py build
python3 run.py finish
~~~

提供 from、to、relation、from_group、to_group。一份无环分区依赖生成 dependency-map.json，图中的同阶段分区排在同一列。带反馈或其他循环的关系采用原结构和实际箭头。

交付时打开可编辑件与渲染页。按本案先写明实际发现或修订，再给支持的数值、位置与产物。若有附加输出契约，在 finish 用 --fields 指向由本次材料得到的字段。

[接口与依赖](METHOD.md) · [本地实测](CHECKS.md) · [公开预览](https://github.com/FBBer/bohrium-cugb-scientific-writing-skills/tree/cugb-p2-six-methods-20261203/period-2-six-previews)
