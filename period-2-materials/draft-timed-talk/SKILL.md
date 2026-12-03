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

## 实际成品

根据原始提纲分配 83 秒或 95 秒。在对应页加入原生测量表或差值图，保留可回查的原始数值。

查看[成品预览](https://raw.githubusercontent.com/FBBer/bohrium-cugb-scientific-writing-skills/cugb-p2-source-draft-20261203/period-2-showcase/draft-timed-talk.png)和[九题图册](https://github.com/FBBer/bohrium-cugb-scientific-writing-skills/tree/cugb-p2-source-draft-20261203/period-2-showcase)。运行 `python3 raw_example.py NEW_FOLDER` 可在新的文件夹生成教学材料，从零构建并重新验证。
