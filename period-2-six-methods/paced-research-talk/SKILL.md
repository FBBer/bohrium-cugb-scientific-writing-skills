---
name: paced-research-talk
description: 按演讲者给定语速、停顿、总用时和原始提纲，生成带口播与补充备注的可编辑报告。
---

# 按语速排练

按演讲者给定语速、停顿、总用时和原始提纲，生成带口播与补充备注的可编辑报告。

默认输入在 /input，工作区在 /app/work，交付在 /app/output。先读 task.md 与 case.json 的输出契约。以实际文件和实际证据制作可编辑产物。

~~~sh
python3 run.py inspect
python3 run.py draft --source agenda.tsv --seconds 76 --pace 105 --pause 2
python3 run.py build
python3 run.py finish
~~~

提纲字段包含 title、claim、notes 和可选的 spoken、seconds。spoken 是作者提供的口播句，余下的原文留在补充备注。阅读 pace-report.json 核对每页用时和稿量。

交付时打开可编辑件与渲染页。按本案先写明实际发现或修订，再给支持的数值、位置与产物。若有附加输出契约，在 finish 用 --fields 指向由本次材料得到的字段。

[接口与依赖](METHOD.md) · [本地实测](CHECKS.md) · [公开预览](https://github.com/FBBer/bohrium-cugb-scientific-writing-skills/tree/cugb-p2-six-methods-20261203/period-2-six-previews)
