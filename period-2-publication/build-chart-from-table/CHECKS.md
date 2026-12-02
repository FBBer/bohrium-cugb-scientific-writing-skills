# 科研数据图表生成与编辑的公开复核说明

教学数据产生四个完整的同月配对，均值为 3.00 ppm。更换为含缺项的校准 XLSX 后，均值分母自动变为三个完整配对，缺失的一对仍出现在图上。

## 复跑公开教学示例

在此目录按 METHOD.md 运行 example.py，随后执行 run.py inspect、build 和 finish。示例目录中的 input 是源材料，work/plan.json 记录参数。打开输出的原生文件，再按 proof-details.json 查阅整页与局部对照。

本次教学样例重读了 17 份成品与辅助文件，核验 3 项声明。另换材料后实际导出 1 页。测试环境为 Python 3.12、PyMuPDF、Pillow，以及题目需要的 CairoSVG、matplotlib 或 LibreOffice。

测试使用公开论文或自建教学输入。组织方的三个固定案例及白板对照由赛事平台独立运行。
