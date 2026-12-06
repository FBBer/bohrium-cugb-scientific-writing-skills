import json
from pathlib import Path
import sys
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE
from pptx.util import Inches,Pt

f=Path(sys.argv[1])
data=json.loads((f/"pages.json").read_text(encoding="utf8"))
p=Presentation()
p.slide_width,p.slide_height=Inches(13.333),Inches(7.5)
for i,row in enumerate(data):
    s=p.slides.add_slide(p.slide_layouts[5])
    s.background.fill.solid()
    s.background.fill.fore_color.rgb=RGBColor.from_string("F8FBF7")
    title=s.shapes.title
    title.left,title.top,title.width,title.height=map(Inches,(.66,.4,12,1.0))
    title.text=row["title"]
    for par in title.text_frame.paragraphs:
        par.font.size=Pt(29)
        par.font.color.rgb=RGBColor.from_string("203C3B")
        par.font.bold=True
    q=s.shapes.add_textbox(Inches(.91),Inches(1.52),Inches(11.6),Inches(.8)).text_frame.paragraphs[0]
    q.text=row["note"]
    q.font.size=Pt(18)
    q.font.color.rgb=RGBColor.from_string("4D6864")
    q2=s.shapes.add_textbox(Inches(.91),Inches(6.92),Inches(11.6),Inches(.4)).text_frame.paragraphs[0]
    q2.text="Teaching source deck | example using synthetic measurements"
    q2.font.size=Pt(11)
    q2.font.color.rgb=RGBColor.from_string("4D6864")
    if i==1:
        t=s.shapes.add_table(4,2,Inches(.91),Inches(2.55),Inches(9.1),Inches(2.45)).table
        for j,v in enumerate([["Item","Original record"],["Reference","0, 25, 50, 75, 100 mm"],["Input channel","AI0"],["Repeatability rule","At most 0.04 V absolute difference"]]):
            for k,z in enumerate(v):
                t.cell(j,k).text=z
    if i==2:
        ds=CategoryChartData()
        ds.categories=["0","25","50","75","100"]
        ds.add_series("AI0 / V",[.11,.56,1.05,1.55,2.03])
        ch=s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED,Inches(.88),Inches(2.18),Inches(11),Inches(4.28),ds).chart
        ch.category_axis.has_title=True
        ch.category_axis.axis_title.text_frame.text="Reference level / mm"
        ch.value_axis.minimum_scale=0;ch.has_legend=True
        ch.series[0].format.fill.solid()
        ch.series[0].format.fill.fore_color.rgb=RGBColor.from_string("267A64")
    if i==4:
        body=s.shapes.add_textbox(Inches(.91),Inches(2.45),Inches(11.7),Inches(3)).text_frame.paragraphs[0]
        body.text="Retain the reference zero, the measured input channel, and the acceptance record for every run."
        body.font.size=Pt(25);body.font.color.rgb=RGBColor.from_string("267A64")
    s.notes_slide.notes_text_frame.text=row["note"]
p.save(f/"source.pptx")
