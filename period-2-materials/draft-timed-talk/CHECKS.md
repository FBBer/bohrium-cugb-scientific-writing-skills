# 实际复测

时序表中的 25 秒和 45 秒照原表执行，第三页分配 35 秒。转场提示和问答写入讲者备注。新版也校正了 PDF 的负值方向。

本题基于同一输入运行前后两版，另以两套独立材料重跑。可编辑产物和实际渲染均已打开核对。

前后图显示从材料起草的实际结果。

| 复测材料 | 核对项 |
| --- | --- |
| 同材料对照 | {"seconds": [25, 45, 35], "original_value_minus_reference": [-1, 3, 0], "transition_and_question_verified": true, "signed_pdf_geometry_verified": true} |
| raw-scientific-talk-2 | {"pdf_pages": 3, "seconds": [20, 35, 40], "native_comparison": [4.0, 6.0, 5.0]} |
| raw-scientific-talk-1 | {"pdf_pages": 3, "seconds": [22, 28, 33]} |

[成品预览](https://github.com/FBBer/bohrium-cugb-scientific-writing-skills/blob/cugb-p2-layout-review-20261203/period-2-showcase/draft-timed-talk.png)。同目录的 raw_example.py 还提供从空目录开始的教学示例。
