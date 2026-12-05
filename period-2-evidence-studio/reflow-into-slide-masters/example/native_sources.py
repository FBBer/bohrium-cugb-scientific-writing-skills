from pathlib import Path
import sys
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_TICK_LABEL_POSITION
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE
from pptx.dml.color import RGBColor


def template(path, narrow=False):
    p = Presentation()
    p.slide_width = Inches(10 if narrow else 12)
    p.slide_height = Inches(7.5 if narrow else 6.75)
    title = p.slide_layouts[5].placeholders.get(idx=0)
    title.left = Inches(0.63)
    title.top = Inches(0.35)
    title.width = p.slide_width - Inches(1.25)
    title.height = Inches(0.82)
    title.text_frame.paragraphs[0].alignment = PP_ALIGN.LEFT
    # Add the rule to the authentic layout tree so all derived slides inherit it.
    from pptx.oxml import parse_xml
    from pptx.oxml.ns import nsdecls

    rule = parse_xml(
        f'<p:sp {nsdecls("p", "a")}><p:nvSpPr><p:cNvPr id="88" name="Seminar header line"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{p.slide_width}" cy="52000"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:solidFill><a:srgbClr val="267A64"/></a:solidFill><a:ln><a:noFill/></a:ln></p:spPr></p:sp>'
    )
    p.slide_layouts[5].shapes._spTree.insert_element_before(rule, "p:extLst")
    p.save(path)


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
    template(path / "target.pptx", True)
    source_deck(path / "original.pptx")
