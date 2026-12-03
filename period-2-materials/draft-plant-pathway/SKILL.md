---
name: draft-plant-pathway
description: 从给定植物生理观察的实体、区室与关系清单画图，分别保留结合、促进、抑制和相关关系。间接观察用单独线型。
---

# 生物机制图与通路图

从给定植物生理观察的实体、区室与关系清单画图，分别保留结合、促进、抑制和相关关系。间接观察用单独线型。

运行 `python3 run.py inspect`，读取本案的实际材料、受众、格式、尺寸和输出契约。已有修改计划可直接 build。材料结构清楚时，下列调用可从空工作目录起稿。

```sh
python3 run.py draft --source observations.tsv --title "植株光环境观察"
python3 run.py build
python3 run.py finish
```

输入为有来源的节点与作用列表。用 from_group、to_group 设置部位，用 relation 区分直接促进、抑制、结合或相关，并用 condition 保留观察条件。

打开可编辑文件与导出页。最终回答先交代材料支持的发现或实际修订，接着给可核验的数值、对象、位置与输出路径，再说明材料范围。work/answer.json 和 work/answer.md 来自刚刚完成的构建，供按本案契约择取。案例限定输出字段时，用 finish --fields 补足实际字段。

[接口与完整示例](METHOD.md) · [复测材料说明](CHECKS.md) · [公开作品](https://github.com/FBBer/bohrium-cugb-scientific-writing-skills/tree/cugb-p2-source-draft-20261203/period-2-materials/draft-plant-pathway)

## 本版复核

原表可填 certainty 为 indirect 或间接，并填写 condition。间接促进、间接抑制等独立进入图例，相关关系保留无端箭头的虚线。关系的条件同时进入 SVG 说明和证据记录。

打开导出页，核对标题、图例或标注、原始数据及修改范围。答复按本案的实际发现或修订写起，再说明支持它的原文位置、数值、条件与输出文件。

[成品预览](https://github.com/FBBer/bohrium-cugb-scientific-writing-skills/blob/cugb-p2-layout-review-20261203/period-2-showcase/draft-plant-pathway.png) · [九题图册](https://github.com/FBBer/bohrium-cugb-scientific-writing-skills/tree/cugb-p2-layout-review-20261203/period-2-showcase)。运行 `python3 raw_example.py NEW_FOLDER` 可从随包教学材料重新构建。
