---
name: trace-apparatus-connections
description: Draw a technical apparatus and its operating sequence from the actual equipment inventory, named interfaces, connections and recorded procedure. Distinguish material, information, measurement and timing on editable geometry.
---

# 实验装置与技术路线图

按原工艺各自列出设备、接口、输入输出和步骤。标签用来源中的名称，检查每个连接都有两个命名端口。介质传输、检测、控制、信号和操作顺序分开表达。以接口清单核对箭头方向，再按步骤检查使用的部件在设备图中可找到。有尺寸的结构须按任务单位标出。缺失连接若会改变解释，只在证据说明中记录其缺口。

### 用原始文件执行
先打开 /input/case.json、/input/task.md 和题面指定的材料。路径以输入目录为根。确认实际交付对象、原始版式、尺寸、格式、修改范围和结果字段。先做能解释主要问题的一幅图或一页成果，在工作目录保存草稿，再完成其余输出。

从本技能目录调用（默认输入 /input，工作设计 /app/work/scene.json，交付 /app/output）：

    python run.py inspect
    python run.py make --plan /app/work/scene.json
    python run.py check

例中目录和内容只用于学习调用。对实际案例在工作目录填写全新的计划。对话先给研究发现或完成的改动，随后给证据定位、可编辑文件、预览和剩余限制。检查输出目录的 result.json 与真实交付文件逐项对应。

按原始 output_contract 填写真实返回值。plan.result 可嵌入所需 JSON 对象，使用 @case_id、@state、@native、@files、@evidence、@limits 引用实际结果；也可直接填真实标签、数组或数值。若任务另外给了 JSON Schema，用 --schema path 校验；对于文字合同，按原字段、类型、必填项提交对应的 schema。已成稿时执行 python run.py finish --result /app/work/response-structure.json 可重新生成并核验 result.json。



完整参数、原数据定位和交付细节参见 METHOD.md。用 CHECKS.md 对照公开教学示例。公开作品目录见 GITHUB_URL.txt。
