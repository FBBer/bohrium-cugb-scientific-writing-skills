---
name: evidence-defense
description: 根据主稿页和原始科学出处生成独立的可编辑答辩卡，并在主稿对应页保留问题与答案。
---

# 逐条证据答辩

根据主稿页和原始科学出处生成独立的可编辑答辩卡，并在主稿对应页保留问题与答案。

默认输入在 /input，工作区在 /app/work，交付在 /app/output。先读 task.md 与 case.json 的输出契约。以实际文件和实际证据制作可编辑产物。

~~~sh
python3 run.py inspect
python3 run.py draft --source agenda.tsv --questions questions.tsv --slide-count 2 --seconds 92
python3 run.py build
python3 run.py finish
~~~

问答表包含 slide、question、answer、source、loc、quote。查找并核对原文，再生成答辩备用页。主稿和独立备答文件各自可播放，可通过 defense-map.json 回查页码。

交付时打开可编辑件与渲染页。按本案先写明实际发现或修订，再给支持的数值、位置与产物。若有附加输出契约，在 finish 用 --fields 指向由本次材料得到的字段。

[接口与依赖](METHOD.md) · [本地实测](CHECKS.md) · [公开预览](https://github.com/FBBer/bohrium-cugb-scientific-writing-skills/tree/cugb-p2-six-methods-20261203/period-2-six-previews)
