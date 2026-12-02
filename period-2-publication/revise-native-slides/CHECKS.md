# 学术 PPT 生成与编辑的公开复核说明

同一份三页源稿同时勘误备注、表头和原生图表。检查 17 个原生内容字段，图表缓存与内嵌表 Sheet1!B3 均完成指定修订。额外误改相邻单元格和旁页备注时，分别定位到具体单元格与具体页。

## 复跑公开教学示例

在此目录按 METHOD.md 运行 example.py，随后执行 run.py inspect、build 和 finish。示例目录中的 input 是源材料，work/plan.json 记录参数。打开输出的原生文件，再按 proof-details.json 查阅整页与局部对照。

本次教学样例重读了 21 份成品与辅助文件，核验 2 项声明。另换材料后实际导出 2 页。测试环境为 Python 3.12、PyMuPDF、Pillow，以及题目需要的 CairoSVG、matplotlib 或 LibreOffice。

测试使用公开论文或自建教学输入。组织方的三个固定案例及白板对照由赛事平台独立运行。
