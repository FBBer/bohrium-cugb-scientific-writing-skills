---
name: draft-slide-corrections
description: 把勘误表对到原稿页、旧文字或原生图表单元。按可核对的旧值定位，修改后单独核对缓存、工作簿、表格与备注。
---

# 学术 PPT 生成与编辑

把勘误表对到原稿页、旧文字或原生图表单元。按可核对的旧值定位，修改后单独核对缓存、工作簿、表格与备注。

运行 `python3 run.py inspect`，读取本案的实际材料、受众、格式、尺寸和输出契约。已有修改计划可直接 build。材料结构清楚时，下列调用可从空工作目录起稿。

```sh
python3 run.py draft --source corrections.tsv --deck original.pptx
python3 run.py build
python3 run.py finish
```

勘误表用 page、target、old、new。target 支持 text、table、notes、chart。重复文字补 shape 或 shape_id，表格可标 table_row、table_col。原生图表另给 series 和 category。

打开可编辑文件与导出页。最终回答先交代材料支持的发现或实际修订，接着给可核验的数值、对象、位置与输出路径，再说明材料范围。work/answer.json 和 work/answer.md 来自刚刚完成的构建，供按本案契约择取。案例限定输出字段时，用 finish --fields 补足实际字段。

[接口与完整示例](METHOD.md) · [复测材料说明](CHECKS.md) · [公开作品](https://github.com/FBBer/bohrium-cugb-scientific-writing-skills/tree/cugb-p2-source-draft-20261203/period-2-materials/draft-slide-corrections)

## 实际成品

依勘误表定位旧值。一个示例修订原生图表、嵌入工作簿、表头和备注，保留其余页。

查看[成品预览](https://raw.githubusercontent.com/FBBer/bohrium-cugb-scientific-writing-skills/cugb-p2-source-draft-20261203/period-2-showcase/draft-slide-corrections.png)和[九题图册](https://github.com/FBBer/bohrium-cugb-scientific-writing-skills/tree/cugb-p2-source-draft-20261203/period-2-showcase)。运行 `python3 raw_example.py NEW_FOLDER` 可在新的文件夹生成教学材料，从零构建并重新验证。
