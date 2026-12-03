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

## 本版复核

大纲表可填 seconds、role、transition、qa。有指定时长时遵守原表，剩余时间按讲稿及过渡文字分配。讲者备注带过渡和问答；时长、来源与职责写入 timing.json。带正负差值的原生图表保留 PPT 数据，导出的图形核对符号及零线。

打开导出页，核对标题、图例或标注、原始数据及修改范围。答复按本案的实际发现或修订写起，再说明支持它的原文位置、数值、条件与输出文件。

[成品预览](https://github.com/FBBer/bohrium-cugb-scientific-writing-skills/blob/cugb-p2-layout-review-20261203/period-2-showcase/draft-timed-talk.png) · [九题图册](https://github.com/FBBer/bohrium-cugb-scientific-writing-skills/tree/cugb-p2-layout-review-20261203/period-2-showcase)。运行 `python3 raw_example.py NEW_FOLDER` 可从随包教学材料重新构建。
