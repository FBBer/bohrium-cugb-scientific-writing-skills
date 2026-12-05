---
name: map-physiology-evidence
description: Generate or edit a scientific mechanism or biological pathway diagram with compartment-resolved entities, directed and inhibitory edges and conditions supported by original sources.
---

# 生物机制图与通路图

先按物种、组织、处理、时刻分组，把文献原句改写成可检查的主语、谓语、宾语。为因果、转移、相关、观察顺序分别选标记。

1. 读取 /input/case.json 与实际 task.md。抄出 case_id、约束、输出路径和 output_contract 的每个键及类型。运行 python make.py inspect，打开 /app/work/inventory.json 中列出的原件；题名与文件名不能代替证据。
2. 为本案例写 /app/work/plan.json。用 regions 标识实验条件或区室，nodes 放置原始实体与状态，relations 声明 from、to、kind、certainty、condition 及 source。kind 支持 promotes、inhibits、moves、associated、observed-next、binds。线端可选端口和 via 拐点。来自同段的观察关联须给出覆盖两端观察的引文，跨区室事件须核对起点、终点和运输方向。细胞或组织外形可用独立矢量路径添加。 参见 METHOD.md 里的来源写法和原生文件交付方式。
3. 运行 python make.py build 再运行 python make.py check。每个命令从本技能目录启动，可用 --input、--out、--plan 指定其他路径。题面给定的文件名、格式、页数和单位具有优先权。
4. 先隐藏标签看端线是否可辨，再按边逐项比对条件与证据。抑制线应止于横杠，观察关联应保持无方向连线，同一实验中的互补表型不能跨配。图注说明未知环节。 修正发现的问题，再打开最终导出图核验。记录真实改动、来源、尚未确认的内容与文件名，原生 SVG、渲染图和 result.json 一同放入 /app/output。

有既有素材时先编辑指定原件。若本例使用特殊结构、当前辅助程序不能完整处理，可直接用原生编辑工具实现并借助 casework.py finish 交付。尽早保存已完成的可编辑工作，按当前事实标记完成状态。预算按实际题面安排，优先保证核心产物可打开、可复核。

离线教学样例可以用 python example.py /tmp/new-example 在空目录重做。example/plan.json 展示可执行参数，CHECKS.md 记录独立材料上的本地检验。
