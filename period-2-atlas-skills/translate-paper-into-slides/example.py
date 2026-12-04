"""Construct the raw materials of a small teaching example and run the skill."""
import argparse,csv,json,subprocess,sys
from pathlib import Path


def jsonfile(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8')


def textfile(root,name,rows):
    (root/name).write_text('\n'.join(rows)+'\n',encoding='utf8')
    return [{'path':name,'line':i,'quote':text} for i,text in enumerate(rows,1)]


def make_ppt(root,name,template=False):
    from pptx import Presentation
    from pptx.util import Inches,Pt
    from pptx.chart.data import CategoryChartData
    from pptx.enum.chart import XL_CHART_TYPE,XL_TICK_LABEL_POSITION
    from pptx.dml.color import RGBColor
    from pptx.enum.text import PP_ALIGN
    p=Presentation()
    if template:
        p.slide_width=Inches(40/3);p.slide_height=Inches(7.5)
        p._element.sldSz.set('type','screen16x9')
        lo=p.slide_layouts[5];lo.name='研究简报';lo.slide_master._element.cSld.set('name','观测组母版')
        holder=lo.placeholders[0];holder.left=Inches(.75);holder.top=Inches(.26);holder.width=Inches(11.7);holder.height=Inches(.92)
        holder.text_frame.paragraphs[0].alignment=PP_ALIGN.LEFT
        master=lo.slide_master;master.background.fill.solid();master.background.fill.fore_color.rgb=RGBColor.from_string('F7FBFA')
        from copy import deepcopy
        from pptx.enum.shapes import MSO_SHAPE
        from pptx.oxml.ns import qn
        sample=p.slides.add_slide(lo)
        band=sample.shapes.add_shape(MSO_SHAPE.RECTANGLE,0,0,Inches(.13),p.slide_height);band.fill.solid()
        band.fill.fore_color.rgb=RGBColor.from_string('366f77');band.line.fill.background()
        element=deepcopy(band._element)
        element.xpath('.//p:cNvPr')[0].set('id',str(max(s.shape_id for s in lo.shapes)+1))
        lo.shapes._spTree.insert_element_before(element,'p:extLst')
        sample.shapes.title.text='模板示例'
    else:
        page=p.slides.add_slide(p.slide_layouts[5]);page.shapes.title.text='标尺读数复核'
        t=page.shapes.add_textbox(Inches(.65),Inches(1.43),Inches(8.7),Inches(.72));t.name='Field heading'
        paragraph=t.text_frame.paragraphs[0];a=paragraph.add_run();a.text='现场';a.font.bold=True
        a=paragraph.add_run();a.text='初读';a.font.italic=True
        t.text_frame.add_paragraph().text='现场初读保留在原始表中。'
        data=CategoryChartData();data.categories=['甲','乙','丙'];data.add_series('偏差',(-2,0,4))
        c=page.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED,Inches(.65),Inches(2.6),Inches(4.7),Inches(3.5),data)
        c.name='Gauge offsets';c.chart.category_axis.tick_label_position=XL_TICK_LABEL_POSITION.LOW
        tab=page.shapes.add_table(3,2,Inches(5.8),Inches(2.8),Inches(3.42),Inches(1.4));tab.name='Field readings'
        for j,row in enumerate([('点位','偏差 mm'),('甲','−2'),('乙','0')]):
            for k,val in enumerate(row):tab.table.cell(j,k).text=val
        page.notes_slide.notes_text_frame.text='现场讲稿。甲点结果见原始表。'
    p.save(root/name)


def example_plan(root):
    import fitz
    with fitz.open() as doc:
        pg=doc.new_page(width=480,height=380)
        pg.insert_text((35,40),'Teaching paper on terrace measurements',fontsize=17)
        pg.insert_text((35,70),'The surveyed terraces were compared to a common benchmark.',fontsize=11)
        for x,y,tag in [(92,186,'A'),(185,154,'B'),(282,122,'C')]:
            pg.draw_circle((x,y),5,color=(.15,.4,.48),fill=(.20,.48,.53));pg.insert_text((x,225),tag,fontsize=12)
        pg.draw_line((67,208),(311,208));pg.draw_line((67,208),(67,100))
        pg.insert_text((44,93),'Relative elevation (m)',fontsize=10)
        for val,yy in ((1,186),(2,154),(3,122)):
            pg.draw_line((64,yy),(67,yy));pg.insert_text((52,yy+3),str(val),fontsize=9)
        pg.insert_text((39,263),'Figure 1. Recorded elevations of three teaching stations.',fontsize=11)
        doc.save(root/'terrace-paper.pdf')
    make_ppt(root,'institute.pptx',True)
    s={'path':'terrace-paper.pdf','page':1,'quote':'a common benchmark'}
    c={'path':'terrace-paper.pdf','page':1,'quote':'Recorded elevations of three teaching stations'}
    return {'template':'institute.pptx','audience':'测量组新成员','duration':74,'pace':190,'slide_count':2,
         'pages':[{'headline':'三个点位共享同一基准','takeaway':'对照统一基准，才能比较各点位的相对高程。','script':'先明确基准，再读相对位置。示例论文明确使用共同基准。','seconds':31,'refs':[s],'layout':'研究简报',
              'context':[{'text':'基准取自论文方法说明。','ref':s}]},
             {'headline':'三个点位的相对高程','takeaway':'由 A 到 C，相对高程依次为 1、2、3 米。','script':'沿横轴依次读甲乙丙三个点。这个案例只展示所给的三个教学点位。','refs':[c],'layout':'研究简报',
              'exhibit':{'type':'figure','path':'terrace-paper.pdf','page':1,'caption':c,'bbox':[40,80,320,234],'label':'Figure 1'}}]}


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('directory',type=Path)
    parser.add_argument('--prepare',action='store_true');args=parser.parse_args()
    target=args.directory.resolve()
    if target.exists() and any(target.iterdir()):raise ValueError('Use an empty teaching folder.')
    root=target/'input';work=target/'work'
    root.mkdir(parents=True,exist_ok=True);work.mkdir(parents=True,exist_ok=True)
    here=Path(__file__).resolve().parent
    plan=example_plan(root)
    jsonfile(root/'case.json',{'case_id':target.name,'output_contract':{'type':'object','required':['case_id','status','main_result','artifacts','sources','uncertainty','change_records'],
              'properties':{'case_id':{'type':'string'},'status':{'enum':['success','partial']},'artifacts':{'type':'array','minItems':4},'sources':{'type':'array','minItems':1}}}})
    textfile(root,'task.md',['使用本目录教学原件交付可编辑结果、原始来源与实际渲染。'])
    jsonfile(work/'design.json',plan)
    if not args.prepare:
        for action in ('read','create','check'):
            subprocess.run([sys.executable,str(here/'atlas.py'),action,'--input',str(root),'--work',str(work),'--output',str(target/'output')],check=True)


if __name__=='__main__':main()
