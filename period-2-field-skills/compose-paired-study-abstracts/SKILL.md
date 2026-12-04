---
name: compose-paired-study-abstracts
description: Build a single-page graphical abstract around a source-grounded study question, approach, principal finding and its scope. Supports paired measurements, other quantitative exhibits, qualitative scenes and restricted edits.
---

# 图形摘要

从材料提取一句研究问题、一个主要比较、一个有单位的结果和一句适用范围。先确定独立单位，重复测量按源标识与时间点配对。方向固定为后减前，报告完整配对数、排除对象以及中位数和四分位数；核对是否与原文要求的估计量一致。需要原作者的均值、效应量或其他比较时用实际原表和 finding 字段按原定义呈现。定性摘要可用 scene 把对象和关系按实际机制组织为单页。

### 用原始文件执行
先打开 /input/case.json、/input/task.md 和题面指定的材料。路径以输入目录为根。确认实际交付对象、原始版式、尺寸、格式、修改范围和结果字段。先做能解释主要问题的一幅图或一页成果，在工作目录保存草稿，再完成其余输出。

从本技能目录调用（默认输入 /input，工作设计 /app/work/scene.json，交付 /app/output）：

    python run.py inspect
    python run.py make --plan /app/work/scene.json
    python run.py check

例中目录和内容只用于学习调用。对实际案例在工作目录填写全新的计划。对话先给研究发现或完成的改动，随后给证据定位、可编辑文件、预览和剩余限制。检查输出目录的 result.json 与真实交付文件逐项对应。

按原始 output_contract 填写真实返回值。plan.result 可嵌入所需 JSON 对象，使用 @case_id、@state、@native、@files、@evidence、@limits 引用实际结果；也可直接填真实标签、数组或数值。若任务另外给了 JSON Schema，用 --schema path 校验；对于文字合同，按原字段、类型、必填项提交对应的 schema。已成稿时执行 python run.py finish --result /app/work/response-structure.json 可重新生成并核验 result.json。



完整参数、原数据定位和交付细节参见 METHOD.md。用 CHECKS.md 对照公开教学示例。公开作品目录见 GITHUB_URL.txt。
