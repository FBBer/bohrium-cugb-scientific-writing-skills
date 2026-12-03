---
name: draft-paper-talk
description: 从给定论文的原图与图注起草可编辑演示稿，一次把指定图号、物理页、裁切位置与讲者备注对应起来。
---

# 论文转学术 PPT

从给定论文的原图与图注起草可编辑演示稿，一次把指定图号、物理页、裁切位置与讲者备注对应起来。

运行 `python3 run.py inspect`，读取本案的实际材料、受众、格式、尺寸和输出契约。已有修改计划可直接 build。材料结构清楚时，下列调用可从空工作目录起稿。

```sh
python3 run.py draft --source paper.pdf --figures "Figure 1,Figure 2" --seconds 120
python3 run.py build
python3 run.py finish
```

用 --figures 指定原图号，或用 --pages 指定物理页。当页面有多个候选区域时，检查该页后用 --clip PAGE:x0,y0,x1,y1 指明 PDF 点坐标。正文按 PDF 分栏文本块匹配引用该图的陈述。演示页使用独立标题和原图区，讲者备注保存选中的原文，计划保留原图注。

打开可编辑文件与导出页。最终回答先交代材料支持的发现或实际修订，接着给可核验的数值、对象、位置与输出路径，再说明材料范围。work/answer.json 和 work/answer.md 来自刚刚完成的构建，供按本案契约择取。案例限定输出字段时，用 finish --fields 补足实际字段。

[接口与完整示例](METHOD.md) · [复测材料说明](CHECKS.md) · [公开作品](https://github.com/FBBer/bohrium-cugb-scientific-writing-skills/tree/cugb-p2-source-draft-20261203/period-2-materials/draft-paper-talk)

## 本版复核

从 PDF 自动起草时，常规宽度的原图与文字并排，横向原图放入单独的横向图片区。没有模板时按 16:9 起草，提供模板时沿用该模板的画幅。原图物理页码、引用、图注和生成的单独图片对象可核对。

打开导出页，核对标题、图例或标注、原始数据及修改范围。答复按本案的实际发现或修订写起，再说明支持它的原文位置、数值、条件与输出文件。

[成品预览](https://github.com/FBBer/bohrium-cugb-scientific-writing-skills/blob/cugb-p2-layout-review-20261203/period-2-showcase/draft-paper-talk.png) · [九题图册](https://github.com/FBBer/bohrium-cugb-scientific-writing-skills/tree/cugb-p2-layout-review-20261203/period-2-showcase)。运行 `python3 raw_example.py NEW_FOLDER` 可从随包教学材料重新构建。
