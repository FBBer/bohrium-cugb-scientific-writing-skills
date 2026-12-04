---
name: time-an-evidence-talk
description: Organize a paper, data exhibit or field note into an audience-specific timed academic talk. Produce editable PowerPoint pages with the supplied slide master, slide-level claims, source locations, speaker transitions and sourced Q&A.
---

# 学术汇报内容组织

先定听众带走的问题、总时长、页数与预期追问。为每页挑一句可讲的结论和一个对应的图、表或段落，标明从哪一页哪一行能复核。文献图片从原 PDF 指定页裁取，量表和单位保留。数据列可做原生表或图。讲稿解释证据，转场引出下一页。用原文件的母版、版式和页面比例生成 PPTX。重开原生稿，检查逐页用时、讲者备注和每个原图定位。

### 用原始文件执行
先打开 /input/case.json、/input/task.md 和题面指定的材料。路径以输入目录为根。确认实际交付对象、原始版式、尺寸、格式、修改范围和结果字段。先做能解释主要问题的一幅图或一页成果，在工作目录保存草稿，再完成其余输出。

从本技能目录调用（默认输入 /input，工作设计 /app/work/scene.json，交付 /app/output）：

    python run.py inspect
    python run.py make --plan /app/work/scene.json
    python run.py check

例中目录和内容只用于学习调用。对实际案例在工作目录填写全新的计划。对话先给研究发现或完成的改动，随后给证据定位、可编辑文件、预览和剩余限制。检查输出目录的 result.json 与真实交付文件逐项对应。

按原始 output_contract 填写真实返回值。plan.result 可嵌入所需 JSON 对象，使用 @case_id、@state、@native、@files、@evidence、@limits 引用实际结果；也可直接填真实标签、数组或数值。若任务另外给了 JSON Schema，用 --schema path 校验；对于文字合同，按原字段、类型、必填项提交对应的 schema。已成稿时执行 python run.py finish --result /app/work/response-structure.json 可重新生成并核验 result.json。



完整参数、原数据定位和交付细节参见 METHOD.md。用 CHECKS.md 对照公开教学示例。公开作品目录见 GITHUB_URL.txt。
