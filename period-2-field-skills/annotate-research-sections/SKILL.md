---
name: annotate-research-sections
description: Draw or locally revise an editable scientific schematic from the actual source drawing, cross-section, relation description or reviewer changes. Use for scientific objects, boundaries, relation direction, labeled features and source-preserving edits.
---

# 科研示意图生成与编辑

从原图的视角、比例、边界和编号入手。改稿先检查 SVG 的对象、字串及其原始样式，按评语列出最小变更和应保留的图层。用 repair 指定旧值、新值、对象 ID 和评语位置。文本只动命中的原始字符，保留其他 tspan。新增绘图用 scene 把母对象放在子对象之前。区分包含、相邻、先后和因果。要交代相对或绝对比例时，将几何坐标和比例尺还原到材料所给单位。检查投影方向、原始锚点和图例。

### 用原始文件执行
先打开 /input/case.json、/input/task.md 和题面指定的材料。路径以输入目录为根。确认实际交付对象、原始版式、尺寸、格式、修改范围和结果字段。先做能解释主要问题的一幅图或一页成果，在工作目录保存草稿，再完成其余输出。

从本技能目录调用（默认输入 /input，工作设计 /app/work/scene.json，交付 /app/output）：

    python run.py inspect
    python run.py make --plan /app/work/scene.json
    python run.py check

例中目录和内容只用于学习调用。对实际案例在工作目录填写全新的计划。对话先给研究发现或完成的改动，随后给证据定位、可编辑文件、预览和剩余限制。检查输出目录的 result.json 与真实交付文件逐项对应。

按原始 output_contract 填写真实返回值。plan.result 可嵌入所需 JSON 对象，使用 @case_id、@state、@native、@files、@evidence、@limits 引用实际结果；也可直接填真实标签、数组或数值。若任务另外给了 JSON Schema，用 --schema path 校验；对于文字合同，按原字段、类型、必填项提交对应的 schema。已成稿时执行 python run.py finish --result /app/work/response-structure.json 可重新生成并核验 result.json。



完整参数、原数据定位和交付细节参见 METHOD.md。用 CHECKS.md 对照公开教学示例。公开作品目录见 GITHUB_URL.txt。
