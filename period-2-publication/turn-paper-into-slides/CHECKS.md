# 论文转学术 PPT的公开复核说明

用 Friedlingstein 等人的 Global Carbon Budget 2023 原文复跑，图 1、图 2 通过各自图注定位到 PDF 第 5、6 页。两页演示稿保留图例、论文来源和讲者备注。混入错误引文以及超页裁区时，选择器均报告错误。论文 DOI 为 10.5194/essd-15-5301-2023。

## 复跑公开教学示例

在此目录按 METHOD.md 运行 example.py，随后执行 run.py inspect、build 和 finish。示例目录中的 input 是源材料，work/plan.json 记录参数。打开输出的原生文件，再按 proof-details.json 查阅整页与局部对照。

本次教学样例重读了 22 份成品与辅助文件，核验 3 项声明。另换材料后实际导出 2 页。测试环境为 Python 3.12、PyMuPDF、Pillow，以及题目需要的 CairoSVG、matplotlib 或 LibreOffice。

测试使用公开论文或自建教学输入。组织方的三个固定案例及白板对照由赛事平台独立运行。
