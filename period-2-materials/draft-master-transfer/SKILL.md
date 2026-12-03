---
name: draft-master-transfer
description: 把原生 PPT 迁入目标母版。按占位符需求与布局名匹配每张原页，保留图表、工作簿及备注，并记录实际选中的版式。
---

# 学术 PPT 模板与格式适配

把原生 PPT 迁入目标母版。按占位符需求与布局名匹配每张原页，保留图表、工作簿及备注，并记录实际选中的版式。

运行 `python3 run.py inspect`，读取本案的实际材料、受众、格式、尺寸和输出契约。已有修改计划可直接 build。材料结构清楚时，下列调用可从空工作目录起稿。

```sh
python3 run.py draft --deck original.pptx --template template.pptx
python3 run.py build
python3 run.py finish
```

明确 --deck 与 --template。按原页有内容的占位符选目标版式，重名时按母版及版式索引选取。检查图表、备注和一处边缘元素。

打开可编辑文件与导出页。最终回答先交代材料支持的发现或实际修订，接着给可核验的数值、对象、位置与输出路径，再说明材料范围。work/answer.json 和 work/answer.md 来自刚刚完成的构建，供按本案契约择取。案例限定输出字段时，用 finish --fields 补足实际字段。

[接口与完整示例](METHOD.md) · [复测材料说明](CHECKS.md) · [公开作品](https://github.com/FBBer/bohrium-cugb-scientific-writing-skills/tree/cugb-p2-source-draft-20261203/period-2-materials/draft-master-transfer)

## 本版复核

母版适配先匹配真实占位符，再根据已填标题、正文和页脚位置安排独立图表和表格。适配后的形状坐标以及等比变换记录在 content-fit.json。可编辑表格、图表数据和讲者备注仍从原稿读取。

打开导出页，核对标题、图例或标注、原始数据及修改范围。答复按本案的实际发现或修订写起，再说明支持它的原文位置、数值、条件与输出文件。

[成品预览](https://github.com/FBBer/bohrium-cugb-scientific-writing-skills/blob/cugb-p2-layout-review-20261203/period-2-showcase/draft-master-transfer.png) · [九题图册](https://github.com/FBBer/bohrium-cugb-scientific-writing-skills/tree/cugb-p2-layout-review-20261203/period-2-showcase)。运行 `python3 raw_example.py NEW_FOLDER` 可从随包教学材料重新构建。
