---
name: register-scientific-image-features
description: 依据原始图像坐标、尺度和特征记录制作可编辑科研示意图；支持定点修改已有 SVG 和交付其他原生结构图。
---

# 科研示意图生成与编辑

先用原图找出视野、对象和图间关系。遇到像素图先定位原图左上角、裁切框、比例尺的两端和单位。把轮廓、测量轴、散点或边界分成独立组。给每条引线选择图中真正对应的特征点。

输入为显微图、野外剖面或其他实测图像时，使用 registration.py。features[].source 引用原记录的 points、kind 和 label；记录另有 id 时与 source_id 或 id 核对。anchor 是从零起的原图顶点序号。如果材料另有锚点位置，填 anchor_source 指向那个坐标。像素裁切的右、下边界排除，标定允许使用同一张全图内视野以外的标准段。

对纯结构关系图，先写明包含、邻接、先后或因果，再用原生 SVG 分组，保留箭头、线条与标签的独立编辑性。相邻不等于包含。对修改指令先做对象级编辑，在最终图上定位所有被改对象和至少一个邻近未改对象。

由原始像素 p、裁切原点 o、缩放 s 与居中留白 m 得到位置 m+s(p−o)。用第二个已知点检查 x、y 两方向。比例尺显示长度等于目标物理长度乘缩放再除以每源像素的长度。在另一种宽高比、非零裁切原点和物理宽度下分别看一次。

### 运行与交付

从本目录运行以下命令。先打开任务说明和清单列出的原材料，再从空白计划开始。example 仅用于离线试用。先完成第一版并导出，再依据实际图面修订后重新执行 build 和 check。

~~~sh
python run.py inspect --input /input --work /app/work
python run.py build --input /input --work /app/work --plan /app/work/plan.json --out /app/output
python run.py check --input /input --work /app/work --plan /app/work/plan.json --out /app/output
~~~

读取 /input/case.json 与存在的 /input/task.md，优先满足该题指定的文件名、结构、图幅和分辨率。把读者实际需要的结论写入主结果，逐项填入原题要求的来源、限制与输出。离线演示运行 python example.py /tmp/my-case。具体计划与编辑方式见 METHOD.md，测试材料与复核方法见 CHECKS.md。
