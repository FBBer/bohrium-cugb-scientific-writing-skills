"""Generate an editable teaching slide template using native layouts."""

from pathlib import Path
from pptx import Presentation
from pptx.util import Inches
from pptx.oxml import parse_xml
from pptx.oxml.ns import nsdecls


def prepare(path):
    d = Presentation()
    d.slide_width = Inches(12)
    d.slide_height = Inches(6.75)
    layout = d.slide_layouts[5]
    title = layout.placeholders.get(idx=0)
    title.left = Inches(0.73)
    title.top = Inches(0.37)
    title.width = Inches(10.6)
    title.height = Inches(0.76)
    band = parse_xml(
        f'<p:sp {nsdecls("p", "a")}><p:nvSpPr><p:cNvPr id="70" name="Field seminar rule"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{d.slide_width}" cy="46000"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:solidFill><a:srgbClr val="267A64"/></a:solidFill><a:ln><a:noFill/></a:ln></p:spPr></p:sp>'
    )
    layout.shapes._spTree.insert_element_before(band, "p:extLst")
    d.save(Path(path) / "seminar.pptx")
