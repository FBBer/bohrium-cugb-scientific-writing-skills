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

## 本版用法

关系表可使用 contains 或“包含”。把父对象写在 from、子对象写在 to，用稳定的 from_id/to_id 区分实体。多层归属画成可编辑 SVG 嵌套对象，原文明确记录的流程、证据或信号才使用连线。若一个子对象有多个父对象或原表形成环，先回源核对路径和归属。

python3 run.py draft --source relationships.tsv

打开 figure.svg 和 figure.pdf，逐一核对嵌套、箭头端点与标签。containment-map.json、relationship-view.svg、source-to-objects.json 分别保留父子关系、原表位置与反向索引。已有 SVG 使用原来的局部编辑接口。

[用实际材料生成的预览](https://github.com/FBBer/bohrium-cugb-scientific-writing-skills/blob/cugb-p2-three-evidence-20261203/period-2-showcase/draft-research-schematic.png)。运行 `python3 raw_example.py NEW_FOLDER` 可从随包教学材料复测。
