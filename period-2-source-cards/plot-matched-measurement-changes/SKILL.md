---
name: plot-matched-measurement-changes
description: 把配对测量和条件变化绘为可编辑数据图，核对单位、数值、缺测、来源行及有符号差值；也支持定向编辑已有统计图。
---

# 科研数据图表生成与编辑

先确定观测单位、条件、重复层级、量纲、缺值编码和欲展示的估计量。把同一对象两次观测的键写出来。并列条件无法逐对象配对时应使用独立样本图。

paired.py 接受 CSV、TSV、XLSX，data 记录 file、可选 sheet/header、unit_id、condition、value，levels 给出有方向的两个条件。若资料提供单位，给 unit_source 一个原行或原表头的准确定位。空心圆和菱形为原始读数，右侧以零线为参照显示第二条件减第一条件。单端缺失应保留可用点。

热图要核对行列和色标范围，保留真实的零。区间图先确定 SD、SE、CI 或范围；材料未给区间含义，就展示原始观测并说明依据。多面板使用相同比较基准，显著性标志只来自材料中明示的分析。

从轴刻度独立反算两个端点和差值，至少选一对正值、负值、零值和一条缺测记录。互换条件时差值符号翻转；重排数据行时同一对象的两个值保持一致。遇到重复键要查明重复实验或分层字段。

### 运行与交付

从本目录运行以下命令。先打开任务说明和清单列出的原材料，再从空白计划开始。example 仅用于离线试用。先完成第一版并导出，再依据实际图面修订后重新执行 build 和 check。

~~~sh
python run.py inspect --input /input --work /app/work
python run.py build --input /input --work /app/work --plan /app/work/plan.json --out /app/output
python run.py check --input /input --work /app/work --plan /app/work/plan.json --out /app/output
~~~

读取 /input/case.json 与存在的 /input/task.md，优先满足该题指定的文件名、结构、图幅和分辨率。把读者实际需要的结论写入主结果，逐项填入原题要求的来源、限制与输出。离线演示运行 python example.py /tmp/my-case。具体计划与编辑方式见 METHOD.md，测试材料与复核方法见 CHECKS.md。
