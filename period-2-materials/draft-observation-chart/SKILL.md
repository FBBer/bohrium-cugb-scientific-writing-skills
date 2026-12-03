---
name: draft-observation-chart
description: 从原始表生成可编辑数据图。原值、配对单位、差值方向、数值的单位与缺测处理均可对回源行。
---

# 科研数据图表生成与编辑

从原始表生成可编辑数据图。原值、配对单位、差值方向、数值的单位与缺测处理均可对回源行。

运行 `python3 run.py inspect`，读取本案的实际材料、受众、格式、尺寸和输出契约。已有修改计划可直接 build。材料结构清楚时，下列调用可从空工作目录起稿。

```sh
python3 run.py draft --source measurements.csv --x time --y signal --unit mV --graph line
python3 run.py build
python3 run.py finish
```

横纵轴用原始列名指定。--graph scatter、line 或 bar 可保留原始系列。配对数据使用 --graph paired --pair 对象列 --condition 条件列 --levels 基准组 比较组 --y 测量列。差值为后者减前者。

打开可编辑文件与导出页。最终回答先交代材料支持的发现或实际修订，接着给可核验的数值、对象、位置与输出路径，再说明材料范围。work/answer.json 和 work/answer.md 来自刚刚完成的构建，供按本案契约择取。案例限定输出字段时，用 finish --fields 补足实际字段。

[接口与完整示例](METHOD.md) · [复测材料说明](CHECKS.md) · [公开作品](https://github.com/FBBer/bohrium-cugb-scientific-writing-skills/tree/cugb-p2-source-draft-20261203/period-2-materials/draft-observation-chart)

## 实际成品

Palmer Penguins 的 344 行原表有 342 个可画观测。三种形状和颜色对应物种，另一套数据核对配对差与缺配。

查看[成品预览](https://raw.githubusercontent.com/FBBer/bohrium-cugb-scientific-writing-skills/cugb-p2-source-draft-20261203/period-2-showcase/draft-observation-chart.png)和[九题图册](https://github.com/FBBer/bohrium-cugb-scientific-writing-skills/tree/cugb-p2-source-draft-20261203/period-2-showcase)。运行 `python3 raw_example.py NEW_FOLDER` 可在新的文件夹生成教学材料，从零构建并重新验证。
