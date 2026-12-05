from pathlib import Path
import sys
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_TICK_LABEL_POSITION
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE
from pptx.dml.color import RGBColor


def chart(p, s):
    v = CategoryChartData()
    v.categories = ["North", "South", "West"]
    v.add_series("Offset (mm)", [-0.8, 1.4, 0.3])
    c = s.shapes.add_chart(
        XL_CHART_TYPE.COLUMN_CLUSTERED,
        Inches(0.85),
        Inches(1.6),
        Inches(5.35),
        Inches(3.35),
        v,
    )
    c.name = "Station offsets"
    c.chart.has_legend = False
    c.chart.value_axis.minimum_scale = -1.0
    c.chart.value_axis.maximum_scale = 2.0
    c.chart.value_axis.major_unit = 0.5
    c.chart.category_axis.tick_label_position = XL_TICK_LABEL_POSITION.LOW
    series = c.chart.series[0]
    series.invert_if_negative = False
    series.format.fill.solid()
    series.format.fill.fore_color.rgb = RGBColor.from_string("267A64")
    return c


def source_deck(path):
    p = Presentation()
    p.slide_width = Inches(12)
    p.slide_height = Inches(6.75)
    s = p.slides.add_slide(p.slide_layouts[5])
    s.shapes.title.text = "Three stations in the survey"
    chart(p, s)
    t = s.shapes.add_table(3, 2, Inches(6.55), Inches(1.85), Inches(4.4), Inches(2.2))
    t.name = "Reading table"
    for i, row in enumerate(
        [["Station", "Offset (mm)"], ["South", "1.4"], ["West", "0.3"]]
    ):
        for j, val in enumerate(row):
            t.table.cell(i, j).text = val
    s.notes_slide.notes_text_frame.text = (
        "State the sign convention. South was provisionally recorded as 1.4 mm."
    )
    s = p.slides.add_slide(p.slide_layouts[1])
    s.shapes.title.text = "Carry the survey book into the field"
    s.placeholders[
        1
    ].text = "Keep the site labels and sign convention.\nThe figures are fictional teaching data."
    s.notes_slide.notes_text_frame.text = "Retain the original survey book."
    p.save(path)


def prepare(path):
    source_deck(path / "original.pptx")
