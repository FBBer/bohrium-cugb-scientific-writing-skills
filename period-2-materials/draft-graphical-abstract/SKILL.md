---
name: draft-graphical-abstract
description: 从原始观测直接生成图形摘要与数据插图，主发现使用原表的有效观测，图注标明缺测与适用条件。
---

# Graphical Abstract（图形摘要）

从原始观测直接生成图形摘要与数据插图，主发现使用原表的有效观测，图注标明缺测与适用条件。

运行 `python3 run.py inspect`，读取本案的实际材料、受众、格式、尺寸和输出契约。已有修改计划可直接 build。材料结构清楚时，下列调用可从空工作目录起稿。

```sh
python3 run.py draft --source temperature.csv --x time --y temperature --unit °C --x-unit min
python3 run.py build
python3 run.py finish
```

以数值横坐标和实际观测列生成实测范围与可编辑插图。给出 --x-unit 与 --unit。空读数让曲线出现缺口；要求关系叙事的案例可用 --edges 指定原关系表。

打开可编辑文件与导出页。最终回答先交代材料支持的发现或实际修订，接着给可核验的数值、对象、位置与输出路径，再说明材料范围。work/answer.json 和 work/answer.md 来自刚刚完成的构建，供按本案契约择取。案例限定输出字段时，用 finish --fields 补足实际字段。

[接口与完整示例](METHOD.md) · [复测材料说明](CHECKS.md) · [公开作品](https://github.com/FBBer/bohrium-cugb-scientific-writing-skills/tree/cugb-p2-source-draft-20261203/period-2-materials/draft-graphical-abstract)

## 本版复核

带原始数值序列的图形摘要让测量曲线作为主图。实测极值、原始行号和横坐标由原表计算。空值保留在 inset-data-map.json；两侧已有观测之间的缺测断开曲线。

打开导出页，核对标题、图例或标注、原始数据及修改范围。答复按本案的实际发现或修订写起，再说明支持它的原文位置、数值、条件与输出文件。

[成品预览](https://github.com/FBBer/bohrium-cugb-scientific-writing-skills/blob/cugb-p2-layout-review-20261203/period-2-showcase/draft-graphical-abstract.png) · [九题图册](https://github.com/FBBer/bohrium-cugb-scientific-writing-skills/tree/cugb-p2-layout-review-20261203/period-2-showcase)。运行 `python3 raw_example.py NEW_FOLDER` 可从随包教学材料重新构建。
