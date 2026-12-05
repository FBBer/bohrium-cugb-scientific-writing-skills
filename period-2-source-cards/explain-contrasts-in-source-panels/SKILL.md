---
name: explain-contrasts-in-source-panels
description: 依据论文图表或原始数据制作可编辑的图形摘要，将研究问题、关键证据和有限结论组织成一张可独立阅读的图。
---

# 图形摘要

先读原始图题、研究对象和目标读者，选择最能回答研究问题的一条证据。把论断写成含比较对象或观察条件的短句；确认效应方向、例外和证据范围。主证据在缩小后仍需可辨。

abstract_panels.py 接受 1 到 4 组按源列配对的观测，在统一坐标域展示原始点。每组 x/y、筛选和单位单独核对，回归线只在该组原始 x 范围内绘制。需要从已有论文抽取时，paper_figure.source 指定 PDF 的物理页加 box 或原图 pixels，caption_source 单列原图题位置。story[].metric 可将实际计算的值写入正文。

如材料没有量化观测，可选用方法—观察—限制的构图。没有原始读数时使用准确的图号和图注，分别标记原图裁片、作者重绘与示意。针对期刊方向、字数和版心重新组织各区；保持一条清楚的阅读路径。

先读图外侧文字，再遮住文字读四组点云。复算一组回归系数和每个样本数；检查非线性、离群点、杠杆点及各自足以支持的判断。斜率接近不能表述成完全相同。原图裁切须保留坐标、图例、单位与许可要求。

### 运行与交付

从本目录运行以下命令。先打开任务说明和清单列出的原材料，再从空白计划开始。example 仅用于离线试用。先完成第一版并导出，再依据实际图面修订后重新执行 build 和 check。

~~~sh
python run.py inspect --input /input --work /app/work
python run.py build --input /input --work /app/work --plan /app/work/plan.json --out /app/output
python run.py check --input /input --work /app/work --plan /app/work/plan.json --out /app/output
~~~

读取 /input/case.json 与存在的 /input/task.md，优先满足该题指定的文件名、结构、图幅和分辨率。把读者实际需要的结论写入主结果，逐项填入原题要求的来源、限制与输出。离线演示运行 python example.py /tmp/my-case。具体计划与编辑方式见 METHOD.md，测试材料与复核方法见 CHECKS.md。
