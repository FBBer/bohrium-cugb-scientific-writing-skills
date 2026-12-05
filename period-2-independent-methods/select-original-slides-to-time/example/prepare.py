"""Generate the offline case's editable original with recognizable shapes and original notes."""

from pathlib import Path
import csv
import json
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.util import Inches, Pt
from pptx.enum.chart import XL_CHART_TYPE
from pptx.dml.color import RGBColor


def prepare(source):
    d = Path(source)
    titles = json.loads((d / "titles.json").read_text())
    descriptions = (d / "study.md").read_text().splitlines()
    with (d / "readings.csv").open(newline="") as f:
        readings = list(csv.DictReader(f))
    pr = Presentation()
    pr.slide_width = Inches(12)
    pr.slide_height = Inches(7.5)
    for i, title in enumerate(titles):
        slide = pr.slides.add_slide(pr.slide_layouts[5])
        slide.background.fill.solid()
        slide.background.fill.fore_color.rgb = RGBColor.from_string("F7FAF6")
        title_shape = slide.shapes.title
        title_shape.text = title
        title_shape.left = Inches(0.72)
        title_shape.top = Inches(0.52)
        title_shape.width = Inches(10.5)
        title_shape.height = Inches(0.9)
        for line in title_shape.text_frame.paragraphs:
            for run in line.runs:
                run.font.size = Pt(31)
                run.font.bold = True
                run.font.color.rgb = RGBColor.from_string("267A64")
        info = slide.shapes.add_textbox(
            Inches(0.8), Inches(1.75), Inches(10.3), Inches(0.74)
        )
        info.text = descriptions[i]
        for para in info.text_frame.paragraphs:
            for run in para.runs:
                run.font.size = Pt(22)
                run.font.color.rgb = RGBColor.from_string("203C3B")
        if i == 1:
            chart = CategoryChartData()
            chart.categories = [v["槽段"] for v in readings]
            for var in ("读数1", "读数2"):
                chart.add_series(var, [float(v[var]) for v in readings])
            unit = slide.shapes.add_chart(
                XL_CHART_TYPE.COLUMN_CLUSTERED,
                Inches(0.83),
                Inches(2.65),
                Inches(9.35),
                Inches(3.51),
                chart,
            )
            for j, ser in enumerate(unit.chart.series):
                ser.format.fill.solid()
                ser.format.fill.fore_color.rgb = RGBColor.from_string(
                    ("267A64", "376B91")[j]
                )
            unit.chart.has_legend = True
            unit.chart.value_axis.minimum_scale = 0
        credit = slide.shapes.add_textbox(
            Inches(0.8), Inches(6.85), Inches(9), Inches(0.39)
        )
        credit.text = "合成教材原稿 · 数据行与讲者说明留存"
        for r in credit.text_frame.paragraphs[0].runs:
            r.font.size = Pt(12)
            r.font.color.rgb = RGBColor.from_string("536B67")
        slide.notes_slide.notes_text_frame.text = (
            f"原备注（第 {i + 1} 页）\n" + descriptions[i]
        )
    pr.save(d / "original.pptx")
