---
name: map-conditioned-plant-states
description: 从原始生物学材料生成可编辑的条件—状态关系图，把材料中的观察、机制解释和推测逐边区分；可编辑原通路图。
---

# 生物机制图与通路图

按对象、物种或系统、位置、时间和对照建立记录。先写观察到的变化，再识别作者给出的机制解释。为每条边标出起点、终点、方向、关系类型、证据等级及具体图号或句子。

states.py 左侧使用 regions、entities、links，右侧 observations 从原表读取 condition/outcome/status。observed-later 表示时序；activates 用箭头，inhibits 用平端，associated 仅表达关联。结构化记录内已给出的标签、方向和证据等级必须匹配。每个条件用实质结果描述，直接引文、转述和示意应在注解中辨清。

可用已有路径图做对象级编辑；多组织、多阶段或多个尺度时分面。局部证据不能外推到全部时间或所有条件。另一份材料只提供文字时，定位原句并人工核对名词、否定、条件与比较方向。

先遮住图题，从端点形状和图例读回关系，再跟材料逐条比较。检查调换方向、把推测写成实测、倒置典型状态、把对照放错条件时能否被发现。

### 运行与交付

从本目录运行以下命令。先打开任务说明和清单列出的原材料，再从空白计划开始。example 仅用于离线试用。先完成第一版并导出，再依据实际图面修订后重新执行 build 和 check。

~~~sh
python run.py inspect --input /input --work /app/work
python run.py build --input /input --work /app/work --plan /app/work/plan.json --out /app/output
python run.py check --input /input --work /app/work --plan /app/work/plan.json --out /app/output
~~~

读取 /input/case.json 与存在的 /input/task.md，优先满足该题指定的文件名、结构、图幅和分辨率。把读者实际需要的结论写入主结果，逐项填入原题要求的来源、限制与输出。离线演示运行 python example.py /tmp/my-case。具体计划与编辑方式见 METHOD.md，测试材料与复核方法见 CHECKS.md。
