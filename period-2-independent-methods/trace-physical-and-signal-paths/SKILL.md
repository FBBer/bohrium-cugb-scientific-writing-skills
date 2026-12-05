---
name: trace-physical-and-signal-paths
description: 构建可编辑实验装置图，检查真实设备端口、载体类型、方向、回流及原接线依据。
---

# 台架物理与信号通路

沿原设备图追踪每一种载体，分别记录样品、流体、光或电信号。单独标出回流和控制，核对测量位置和记录端的编号。

circuit.py 从 apparatus 读取 devices 与 links。端口明确 medium、direction、side 和 fraction。链接使用设备 ID 与端口名，positions 只改变布局，routes 可以把线绕过标签。图例按出现的实际通道生成。

遮住题头沿箭头走完主回路和测量路径。对照实际端口、传感器、读数记录，区分相交导线与连接。照片可做接线核查依据，原生设备符号继续可编辑。

## 实际运行

先打开 /input/case.json、/input/task.md 和任务指定的真正原材料，核对 case_id、操作目标及输出合同。以下命令显示标准入口，均相对于本 Skill 的目录。先在工作目录制成一份原生稿，再检查实际导出件，按内容和版面修订一次。

~~~sh
python run.py inspect --input /input --work /app/work
python run.py build --input /input --work /app/work --out /app/output --plan /app/work/plan.json
python run.py check --input /input --work /app/work --out /app/output --plan /app/work/plan.json
~~~

根据本案材料写 plan.json，从本 Skill 的计划结构读字段。输入案型与附带的专用构图不同，可以直接在 /app/work 创建符合本案要求的可编辑原稿，并用 run.py finish 整理交付。每个事实用 至少一个真实源位置。长步骤先保存原生稿和证据，图像质量以实际出版文件为准。只使用输入中的数据和公开的必要说明。参赛固定案例的实际效果由平台运行确定。

离线执行 python example.py /tmp/teaching-case，演示读取真实示例资料并生成可编辑文件、PDF、PNG。METHOD.md 解释源定位与任何自定义输出合同。CHECKS.md 记录独立复查及可重现的数据。
