---
name: migrate-native-slide-layouts
description: Apply a supplied scientific PowerPoint template to a real starting deck. Rebind slides to the original target master and named layouts, map placeholders and fit editable figures, charts and tables across canvas sizes.
---

# 学术 PPT 模板与格式适配

先打开原始演示和指定模板，读取实际母版、版式及占位符索引。为每一张原稿页选择目标版式，写明标题、正文和页脚在新布局中的角色。使用 target_slot 或目标框承载原生表、图及图片。等比映射原稿的内容区，留下目标机构要求的题头和页脚。完成后逐页检查真正引用的母版、版式、可编辑对象、备注、图片比例和内容边界。

在 /input/case.json 和 /input/task.md 读取原任务，优先使用材料中指定的论文、原稿、模板和输出合同。在技能目录运行：

    python workflow.py inspect --inventory /app/work/inventory.json
    python workflow.py build --plan /app/work/plan.json
    python workflow.py check

默认交付目录为 /app/output。输入与交付目录可分别用 --input、--out 指定。plan.json 由当次原材料形成，example.py 可在独立目录演示调用。返回给用户时先说明主要结果，再给原生文件、来源定位及仍需确认的内容。

详见 METHOD.md 的字段和异常处理，CHECKS.md 给出实际复测结果。

## 从新模板的具名版式建立映射

在 inventory.json 查每个母版下的 layouts、占位符 idx 以及旧稿的对象编号。仅把真正承担同一语义角色的对象放入该占位符。区分自由图形、已填图表、已填表格和从源版式继承边框的图片。用真实模板与输出投影并排比对，检查页脚、标题位置、长轴标和裁切。

先读 inspect 产生的 inventory.json，再根据本次任务编写 /app/work/plan.json。受众、总时间、幻灯片数量、模板名称及文件命名以题面为准。如果案例要求固定文件名，复制通过校验的成品到该名字，给结果字段填真实相对路径。运行 check 后按每页投影大小检查图、表、公式与页脚，再报告完成的内容、可编辑文件和出处。
