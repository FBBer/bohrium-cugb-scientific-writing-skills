---
name: assemble-timed-evidence-talks
description: 把已有论文、数据、原始幻灯片和模板组织成指定听众与时长的学术汇报，交付带讲者备注、可编辑图表和逐页证据的 PPTX。
---

# 学术汇报内容组织

把听众、总时长、要回答的核心问题和最后要做的决定写成一句话。为每页选定一个主张、一份证据、所需秒数和下一页的自然过渡。准备最可能的一个追问，用材料能支持的范围作答。

talk.py 读取 tracks、pages 与 track。本地示例含长短两条路径。compose 根据原生母版版式生成，可插入真实可编辑图表、表格或有图注的原图。sequence-original 使用已有 PPTX 的确切页号重新排列，保留所选页的形状树、原备注及图表。源页和论据按页落入 evidence.json；讲者备注含累计起止时间。

按要求给出准时讲完的版本。测量文字与图表在投影时的可读性。评审场景优先贡献和可检验证据，协作讨论优先局限与待定决策，提高或降低术语密度，保持同一来源口径。将省略页及理由、备答与参考图写在变更记录和备注。

用另一组时长、原生 4:3 或 16:9 模板、重新安排原页的场景检验。依次打开 PPTX、备注和 PDF，每页核对标题、引用、图表数字和版式。时长要用实际计划之和；需现场语速时单独试讲并说明。

### 运行与交付

从本目录运行以下命令。先打开任务说明和清单列出的原材料，再从空白计划开始。example 仅用于离线试用。先完成第一版并导出，再依据实际图面修订后重新执行 build 和 check。

~~~sh
python run.py inspect --input /input --work /app/work
python run.py build --input /input --work /app/work --plan /app/work/plan.json --out /app/output
python run.py check --input /input --work /app/work --plan /app/work/plan.json --out /app/output
~~~

读取 /input/case.json 与存在的 /input/task.md，优先满足该题指定的文件名、结构、图幅和分辨率。把读者实际需要的结论写入主结果，逐项填入原题要求的来源、限制与输出。离线演示运行 python example.py /tmp/my-case。具体计划与编辑方式见 METHOD.md，测试材料与复核方法见 CHECKS.md。
