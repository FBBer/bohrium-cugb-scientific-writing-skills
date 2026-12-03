---
name: exact-svg-edits
description: 按勘误表提供的对象 ID 核对原始 SVG 的旧文字与属性，保留相关图层和其他对象。
---

# 示意图局部勘误

按勘误表提供的对象 ID 核对原始 SVG 的旧文字与属性，保留相关图层和其他对象。

默认输入在 /input，工作区在 /app/work，交付在 /app/output。先读 task.md 与 case.json 的输出契约。以实际文件和实际证据制作可编辑产物。

~~~sh
python3 run.py inspect
python3 run.py draft --original-svg original.svg --source changes.tsv
python3 run.py build
python3 run.py finish
~~~

勘误表填写 id、property、old、new。文字可跨原有 tspan。更换箭头引用原稿内现有定义。检查 svg-object-diff.json 中的对象变更，以及相邻的原始科学标注。

交付时打开可编辑件与渲染页。按本案先写明实际发现或修订，再给支持的数值、位置与产物。若有附加输出契约，在 finish 用 --fields 指向由本次材料得到的字段。

[接口与依赖](METHOD.md) · [本地实测](CHECKS.md) · [公开预览](https://github.com/FBBer/bohrium-cugb-scientific-writing-skills/tree/cugb-p2-six-methods-20261203/period-2-six-previews)
