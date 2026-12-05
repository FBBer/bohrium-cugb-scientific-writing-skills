# 示例与来源核验

依据 1973 年 R datasets::airquality 观测绘制四个月的月初读数偏差与 NA。独立例确认 0.00024 不会被隐藏为零，真实零和显式缺测可辨。 [R datasets::airquality](https://stat.ethz.ch/R-manual/R-devel/library/datasets/html/airquality.html) · [数据镜像](https://vincentarelbundock.github.io/Rdatasets/doc/datasets/airquality.html)

用 example.py 生成真实原生稿和导出。在 output/audit.json 查看尺寸和页数，从 verified-facts.json 回查实际数值和对象。实际文件使用 output 子目录。独立材料与截图见公开作品集。
