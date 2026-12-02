---
name: build-chart-from-table
description: 从真实观测表生成或修改可编辑数据图，复算关键差值、比值和缺测处理。
---

# 科研数据图表生成与编辑

从原始表格比较数值。用完整配对核算差值；写出样本数、原单位和比较范围。

收到任务后先执行 `python3 run.py inspect`。在 production-brief.json 核对横纵轴单位、配对键、缺测与重复、观测单位及误差线含义。有 CSV 或 TSV 时，table-audit.json 给出原列名、单位、原行列位置、空值和截尾值。短语顺序不同或中英混排时，用 `python3 retrieve.py "检索词" --file 原文件名` 找到原句后再决定如何引用。

交付时先给一句由材料支持的结论，再给能重开的图元、页码或单元格，最后写适用范围。按任务需要使用原生阅读标注、指定对象保护、局部放大和印刷导出。各项可选参数见 METHOD.md。delivery-index.json 列出最终文件名、散列及原生对象，自带教学材料可用 example.py 在空目录运行。运行失败时应先修复源材料或字段，再执行 build 和 finish。

读列名和单位，确定每一行代表的观测单位及纵横坐标；对重复测量保留配对键。以真实单元格复算主比较，明确差值方向、分母、单位和小数位。区分 0 与缺测，误差线的含义和显著性需要来源支持。若输入是一般时序或分组图，可直接用普通 chart 路径。

1. 读取 `/app/work/case-brief.json`、原任务和原附件。按原字段记录受众、尺寸、页数或编辑范围。检索原句可用 `python3 brief.py "检索词"`，PPT 表格、图表与备注的实际位置见 `/app/work/slide-locations.json`。
2. 用材料写 `/app/work/plan.json`。按本题[接口及最小示例](METHOD.md)选择新建或修改。每个核心结论先落在真实图元或页面，再连接原句、原表行或论文页。可将关键主张写入 facts，用同一份可编辑文件反查可见文字；数值比较直接读原始单元格。将主结论、对应事实 ID 和适用范围写进 answer 的 conclusion、evidence、scope。遇到论文配图，读取 figure-candidates.json，在原页上确认图号和图注再裁图。
3. 执行 `python3 run.py build`。打开实际输出的 PDF 和每一页 PNG，先确认主要发现、图例与阅读顺序，再放大看单位、标签和来源。检查 `object-verification.json`、`evidence.json` 和 `visual-check.json` 中的具体问题，纠正后再导出。单一专用脚本无法实现某个规定布局时，可直接编辑原生文件并按原任务交付。
4. 按案例的原始命名和结构填写余下字段，执行 `python3 run.py finish --fields /app/work/fields.json`。最终给出本次材料支持的结论、数值或比较条件、原始位置和实际产物路径。缺材料、来源互相矛盾或导出失败时，写明受影响的结论及保留下来的文件。平台计算的对照增益由真实运行产生。

[本题源码与使用说明](https://github.com/FBBer/bohrium-cugb-scientific-writing-skills/tree/cugb-p2-publication-20261202/period-2-publication/build-chart-from-table) · [公开复核样例](CHECKS.md)
