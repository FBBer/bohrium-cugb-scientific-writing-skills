# 学术 PPT 模板与格式适配的公开复核说明

使用三页 4:3 演示稿与 16:9 目标模板测过迁移，三页均在实际 PPTX 内核对版式、母版和主题。替换同名版式的主题时，三页均检出偏差；另改单个原表数值也会报告具体对象。

## 复跑公开教学示例

在此目录按 METHOD.md 运行 example.py，随后执行 run.py inspect、build 和 finish。示例目录中的 input 是源材料，work/plan.json 记录参数。打开输出的原生文件，再按 proof-details.json 查阅整页与局部对照。

本次教学样例重读了 23 份成品与辅助文件，核验 2 项声明。另换材料后实际导出 2 页。测试环境为 Python 3.12、PyMuPDF、Pillow，以及题目需要的 CairoSVG、matplotlib 或 LibreOffice。

测试使用公开论文或自建教学输入。组织方的三个固定案例及白板对照由赛事平台独立运行。
