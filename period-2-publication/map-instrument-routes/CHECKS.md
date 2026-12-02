# 实验装置与技术路线图的公开复核说明

双支路回流台架有 7 条连接和两条闭合路线。同一组输入交给第三版和本版，供水线与信号线的长距离重合由 1 段降到 0 段，阈值为 12 个 SVG 坐标单位。反转回流、移去信号箭头后，分别定位到受影响的路径和步骤。

## 复跑公开教学示例

在此目录按 METHOD.md 运行 example.py，随后执行 run.py inspect、build 和 finish。示例目录中的 input 是源材料，work/plan.json 记录参数。打开输出的原生文件，再按 proof-details.json 查阅整页与局部对照。

本次教学样例重读了 16 份成品与辅助文件，核验 2 项声明。另换材料后实际导出 1 页。测试环境为 Python 3.12、PyMuPDF、Pillow，以及题目需要的 CairoSVG、matplotlib 或 LibreOffice。

测试使用公开论文或自建教学输入。组织方的三个固定案例及白板对照由赛事平台独立运行。
