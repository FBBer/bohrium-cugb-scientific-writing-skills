---
name: draft-apparatus
description: 从实际设备端点清单生成可编辑装置图，区别物料输送、反馈回路和测量信号，并支持对指定物理画幅的复核。
---

# 实验装置与技术路线图

从实际设备端点清单生成可编辑装置图，区别物料输送、反馈回路和测量信号，并支持对指定物理画幅的复核。

运行 `python3 run.py inspect`，读取本案的实际材料、受众、格式、尺寸和输出契约。已有修改计划可直接 build。材料结构清楚时，下列调用可从空工作目录起稿。

```sh
python3 run.py draft --source flow.tsv --width-mm 170 --height-mm 105
python3 run.py build
python3 run.py finish
```

from、to、relation 描述独立管线或信号。flow、transfer、feedback、signal 分别对应不同的线型与端点，有设备类别时可填 from_kind、to_kind。--stages 步骤.tsv 可加入原始操作记录的步骤栏。

打开可编辑文件与导出页。最终回答先交代材料支持的发现或实际修订，接着给可核验的数值、对象、位置与输出路径，再说明材料范围。work/answer.json 和 work/answer.md 来自刚刚完成的构建，供按本案契约择取。案例限定输出字段时，用 finish --fields 补足实际字段。

[接口与完整示例](METHOD.md) · [复测材料说明](CHECKS.md) · [公开作品](https://github.com/FBBer/bohrium-cugb-scientific-writing-skills/tree/cugb-p2-source-draft-20261203/period-2-materials/draft-apparatus)

## 本版复核

回流条件使用 feedback 或回流。新绘的装置图将不同端点间的回流布置在装置下方。物料输送和测量信号沿各自通道，保留实际物理画幅与操作步骤原行。

打开导出页，核对标题、图例或标注、原始数据及修改范围。答复按本案的实际发现或修订写起，再说明支持它的原文位置、数值、条件与输出文件。

[成品预览](https://github.com/FBBer/bohrium-cugb-scientific-writing-skills/blob/cugb-p2-layout-review-20261203/period-2-showcase/draft-apparatus.png) · [九题图册](https://github.com/FBBer/bohrium-cugb-scientific-writing-skills/tree/cugb-p2-layout-review-20261203/period-2-showcase)。运行 `python3 raw_example.py NEW_FOLDER` 可从随包教学材料重新构建。
