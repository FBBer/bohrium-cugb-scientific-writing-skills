---
name: connect-instruments-to-calibration
description: 把实验装置、实际物理端口和校准读数合成可编辑装置图或技术路线图，逐项追溯测量仪器、记录通道及操作顺序。
---

# 实验装置与技术路线图

在原说明中分别标记设备、端口、样品流、能量流、信号流和记录。沿实际输入一路读到最终数据列，查明仪器、通道编号、滤选条件和计量单位，注明独立人工读数。

bench.py 将 components 的 ports 与 channels 的 start/end/medium 相连。readings.mapping_source 定位仪器—原始记录对应表；data 给出 file、可选 sheet/header/where、x 和 y。存在结构化映射时程序将逐字段比较；同一仪器的不同端口不可混合。无时序连续证据时保留散点。

只有流程文字时按先决关系、质量检查、记录和结果安排路线，先后顺序用真实事件命名。原装置图有局部修订时更改指定接线和图例；保留外观和既有对象编号。原资料没有仪器参数的地方保留待确认项。

在原始数据中放入不同装置、不同通道或非稳态的记录，再核对画出的点数与每个值。沿装置图检查箭头起端、终端和读数引用。把每一步与实际记录顺序对齐，复查带单位的坐标刻度。

### 运行与交付

从本目录运行以下命令。先打开任务说明和清单列出的原材料，再从空白计划开始。example 仅用于离线试用。先完成第一版并导出，再依据实际图面修订后重新执行 build 和 check。

~~~sh
python run.py inspect --input /input --work /app/work
python run.py build --input /input --work /app/work --plan /app/work/plan.json --out /app/output
python run.py check --input /input --work /app/work --plan /app/work/plan.json --out /app/output
~~~

读取 /input/case.json 与存在的 /input/task.md，优先满足该题指定的文件名、结构、图幅和分辨率。把读者实际需要的结论写入主结果，逐项填入原题要求的来源、限制与输出。离线演示运行 python example.py /tmp/my-case。具体计划与编辑方式见 METHOD.md，测试材料与复核方法见 CHECKS.md。
