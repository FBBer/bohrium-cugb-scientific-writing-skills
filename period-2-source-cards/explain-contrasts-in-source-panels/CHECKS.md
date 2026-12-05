# 复测与复现

教学示例两通道共享六个标定位置。两条拟合线各自受已观察到的取值区间约束。 使用 python example.py /tmp/trial 创建并渲染一份独立样例，再运行 python verify_example.py /tmp/trial 从导出件、原数据和结果复核。

## Anscombe 四重奏

从四个面板的真实轴刻度逆算 44 对观测和 4 条拟合线，逐一与 R 原始向量、CSV 对照。四个斜率约为 0.50009、0.50000、0.49973、0.49991。记录 88 个源单元格，最大投影误差低于 0.00028 个 SVG 坐标单位。重跑的 SVG 与 PNG 字节一致。 [R datasets 的 Anscombe 四重奏说明](https://stat.ethz.ch/R-manual/R-devel/library/datasets/html/anscombe.html)

另从一份多文本段的原生 SVG 出发修正时间标注，核验相邻轮廓和两个字体段，导出 220 dpi TIFF 与 EPS。将源标签改为不匹配值会触发错误，先前已通过的输出仍可复核。

以上为本地独立材料的实测。主办方持有三个正式案例，平台另行运行基础 Agent 对照与评分。
