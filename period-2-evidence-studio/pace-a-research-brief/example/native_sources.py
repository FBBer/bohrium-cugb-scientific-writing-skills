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


def prepare(path):
    template(path / "target.pptx")
