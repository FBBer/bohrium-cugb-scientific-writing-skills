---
name: draft-research-schematic
description: 从有向关系清单直接生成分组、实体和有出处的连线，也可按稳定 ID 在原 SVG 上局部修图。用源 ID 和限定词区分同名探头。
---

# 科研示意图生成与编辑

从有向关系清单直接生成分组、实体和有出处的连线，也可按稳定 ID 在原 SVG 上局部修图。用源 ID 和限定词区分同名探头。

运行 `python3 run.py inspect`，读取本案的实际材料、受众、格式、尺寸和输出契约。已有修改计划可直接 build。材料结构清楚时，下列调用可从空工作目录起稿。

```sh
python3 run.py draft --source edges.tsv --title "热量采集与校正"
python3 run.py build
python3 run.py finish
```

起点、终点、关系可使用 from、to、relation 或中文表头。两端可分别指定 from_id、to_id、from_group、to_group。重名用不同稳定 ID。同一实体须保持分组一致。

打开可编辑文件与导出页。最终回答先交代材料支持的发现或实际修订，接着给可核验的数值、对象、位置与输出路径，再说明材料范围。work/answer.json 和 work/answer.md 来自刚刚完成的构建，供按本案契约择取。案例限定输出字段时，用 finish --fields 补足实际字段。

[接口与完整示例](METHOD.md) · [复测材料说明](CHECKS.md) · [公开作品](https://github.com/FBBer/bohrium-cugb-scientific-writing-skills/tree/cugb-p2-source-draft-20261203/period-2-materials/draft-research-schematic)

## 本版复核

自动计划默认启用折行，超过四个分区时把流程按行布置。每个分区标题单独换行，主图为 figure.svg，关系及原表定位为 relationship-view.svg。修改已有 SVG 时仍按起始稿限制操作。

打开导出页，核对标题、图例或标注、原始数据及修改范围。答复按本案的实际发现或修订写起，再说明支持它的原文位置、数值、条件与输出文件。

[成品预览](https://github.com/FBBer/bohrium-cugb-scientific-writing-skills/blob/cugb-p2-layout-review-20261203/period-2-showcase/draft-research-schematic.png) · [九题图册](https://github.com/FBBer/bohrium-cugb-scientific-writing-skills/tree/cugb-p2-layout-review-20261203/period-2-showcase)。运行 `python3 raw_example.py NEW_FOLDER` 可从随包教学材料重新构建。
