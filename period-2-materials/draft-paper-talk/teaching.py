"""Create only the documented synthetic slide-template and starting-file example."""
from copy import deepcopy
from pptx import Presentation
from pptx.util import Inches,Pt
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.dml.color import RGBColor
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE
def sample_template(path):
    prs=Presentation();prs.slide_width=Inches(13.333);prs.slide_height=Inches(7.5)
    layout=prs.slide_layouts[1];layout.name='观测报告'
    title=layout.placeholders[0];title.left=Inches(.80);title.top=Inches(.52);title.width=Inches(11.75);title.height=Inches(.88)
    body=layout.placeholders[1];body.left=Inches(.83);body.top=Inches(1.72);body.width=Inches(11.5);body.height=Inches(4.8)
    temp=Presentation();source=temp.slides.add_slide(temp.slide_layouts[6])
    shapes=[(.78,.30,.66,.075,'22746D'),(.80,6.87,11.72,.014,'B4C4C0')]
    for ix,(x,y,w,h,color) in enumerate(shapes,1):
        sh=source.shapes.add_shape(MSO_SHAPE.RECTANGLE,Inches(x),Inches(y),Inches(w),Inches(h));sh.fill.solid()
        sh.fill.fore_color.rgb=RGBColor.from_string(color);sh.line.fill.background();elem=deepcopy(sh._element)
        elem.xpath('.//p:cNvPr')[0].set('id',str(100+ix));layout.shapes._spTree.append(elem)
    prs.save(path)
def original_deck(path):
    prs=Presentation()
    rows=[('标尺比对初稿',['同一液面，三个设置。']),('标尺示值对读',[]),('本次数据覆盖三个设置',['记录不足以判断其余量程。'])]
    for i,(title,body) in enumerate(rows):
        s=prs.slides.add_slide(prs.slide_layouts[1]);s.shapes.title.text=title;s.shapes.placeholders[1].text='\n'.join(body)
        if i==1:
            sh=s.shapes.add_table(4,3,Inches(.85),Inches(2),Inches(8.2),Inches(3.6));sh.name='观测表'
            for r,values in enumerate([['设置','标尺甲','标尺乙'],['40','40','41'],['60','60','61'],['80','80','81']]):
                for c,v in enumerate(values):sh.table.cell(r,c).text=v
        s.notes_slide.notes_text_frame.text='教学记录。按设置成对比较。'
    prs.save(path)
