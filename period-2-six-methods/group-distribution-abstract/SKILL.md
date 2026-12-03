---
name: group-distribution-abstract
description: 用实际原表绘制独立分组的分布、样本量和缺测情况，显示中位数及四分位区间。
---

# 分组分布摘要

用实际原表绘制独立分组的分布、样本量和缺测情况，显示中位数及四分位区间。

默认输入在 /input，工作区在 /app/work，交付在 /app/output。先读 task.md 与 case.json 的输出契约。以实际文件和实际证据制作可编辑产物。

~~~sh
python3 run.py inspect
python3 run.py draft --source original.csv --graph distribution --series group --y value --unit g
python3 run.py build
python3 run.py finish
~~~

分组与读数采用不同原始列。四分位数使用排序点在线性插值，坐标为实测数据，纵向偏移用于分开相同位置的符号。group-data-map.json 保留全部读数和原表位置。

交付时打开可编辑件与渲染页。按本案先写明实际发现或修订，再给支持的数值、位置与产物。若有附加输出契约，在 finish 用 --fields 指向由本次材料得到的字段。

[接口与依赖](METHOD.md) · [本地实测](CHECKS.md) · [公开预览](https://github.com/FBBer/bohrium-cugb-scientific-writing-skills/tree/cugb-p2-six-methods-20261203/period-2-six-previews)
