---
name: draft-timed-talk
description: 把作者提供的汇报提纲或陈述表变成逐页论点和讲者备注。按陈述长度分配用户指定的总时长，保留每条陈述的原行。
---

# 学术汇报内容组织

把作者提供的汇报提纲或陈述表变成逐页论点和讲者备注。按陈述长度分配用户指定的总时长，保留每条陈述的原行。

运行 `python3 run.py inspect`，读取本案的实际材料、受众、格式、尺寸和输出契约。已有修改计划可直接 build。材料结构清楚时，下列调用可从空工作目录起稿。

```sh
python3 run.py draft --source outline.md --audience "实验室成员" --seconds 180
python3 run.py build
python3 run.py finish
```

支持带二级小标题的 Markdown 原提纲或 title、claim、notes 原表。指定 --seconds 时，各页时长之和恰为该预算，讲者备注保留原陈述全文。可指定 --evidence-table 记录.csv --on-slide 2，以原生表格展示小型证据表，或用 --comparison 指向对比数据。

打开可编辑文件与导出页。最终回答先交代材料支持的发现或实际修订，接着给可核验的数值、对象、位置与输出路径，再说明材料范围。work/answer.json 和 work/answer.md 来自刚刚完成的构建，供按本案契约择取。案例限定输出字段时，用 finish --fields 补足实际字段。

[接口与完整示例](METHOD.md) · [复测材料说明](CHECKS.md) · [公开作品](https://github.com/FBBer/bohrium-cugb-scientific-writing-skills/tree/cugb-p2-source-draft-20261203/period-2-materials/draft-timed-talk)

## 本版用法

汇报提纲支持 native layout 的确切名称列 layout，也支持零基的“母版索引/版式索引”。提供 PowerPoint 模板、页数、受众与总时长后，读取真实标题和正文占位符，图文使用母版留下的空间。

~~~sh
python3 run.py draft --source agenda.tsv --references references.tsv --template research-template.pptx --slide-count 3 --seconds 135
~~~

逐页证据表字段为 slide、file、loc、quote、kind、clip。kind=text 指向原文或原表定位。kind=figure 采用 p物理页/Figure 编号及图注的准确引文。多图时用 clip 给原 PDF 的点坐标。每页至少有一个可定位出处，遇到引文漂移、页数不符或目标版式空间不足时检查源材料和计划。逐页映射、备注和 presenter-guide.md 一起复阅。

[用实际材料生成的预览](https://github.com/FBBer/bohrium-cugb-scientific-writing-skills/blob/cugb-p2-three-evidence-20261203/period-2-showcase/draft-timed-talk.png)。运行 `python3 raw_example.py NEW_FOLDER` 可从随包教学材料复测。
