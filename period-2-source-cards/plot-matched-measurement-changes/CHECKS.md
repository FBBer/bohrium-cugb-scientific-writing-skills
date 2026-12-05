# 复测与复现

教学示例保留了复测缺失的工件以及正、负、零差值。 使用 python example.py /tmp/trial 创建并渲染一份独立样例，再运行 python verify_example.py /tmp/trial 从导出件、原数据和结果复核。

## 火炬松配对观测

逐条比对 R 原文件和表格的 84 行。14 个种源有 10 年与 20 年的配对数据。反算图中的 28 个端点及 14 个差值，最大误差低于 0.000058 英尺，中位增量为 24.255 英尺。初版 PDF 的图例与脚注重叠 6.804 磅，终版有 18.196 磅净空。换序、倒转时间、缺失端点和重复键均已验证。 [R datasets 的 Loblolly 说明](https://stat.ethz.ch/R-manual/R-devel/library/datasets/html/Loblolly.html)

另从一份多文本段的原生 SVG 出发修正时间标注，核验相邻轮廓和两个字体段，导出 220 dpi TIFF 与 EPS。将源标签改为不匹配值会触发错误，先前已通过的输出仍可复核。

以上为本地独立材料的实测。主办方持有三个正式案例，平台另行运行基础 Agent 对照与评分。
