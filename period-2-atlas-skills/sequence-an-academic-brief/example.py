"""Construct the raw materials of a small teaching example and run the skill."""
import argparse,csv,json,subprocess,sys
from pathlib import Path


def jsonfile(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8')


def textfile(root,name,rows):
    (root/name).write_text('\n'.join(rows)+'\n',encoding='utf8')
    return [{'path':name,'line':i,'quote':text} for i,text in enumerate(rows,1)]


def sheetfile(root,name,columns,rows):
    with (root/name).open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f);w.writerow(columns);w.writerows(rows)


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
    make_ppt(root,'institute.pptx',True)
    a,b,c=textfile(root,'survey-notes.txt',['三个点位使用同一校准基准。','甲点偏差为 −2 mm，乙点为 0 mm，丙点为 4 mm。','现有数据仅涵盖本次测量的三个点位。'])
    sheetfile(root,'readings.csv',['点位','偏差 (mm)'],[('甲',-2),('乙',0),('丙',4)])
    return {'template':'institute.pptx','audience':'野外测量组','duration':87,'pace':190,'slide_count':3,'pages':[
      {'headline':'先对齐读数基准','takeaway':'三个测点的偏差共享一个基准。','script':'请先看测量采用的同一校准基准，再决定能否直接比较三个点。','transition':'下面读原表。','refs':[a],'layout':'研究简报','seconds':21,'context':[{'text':'样点为甲、乙、丙三个测点。','ref':b}]},
      {'headline':'三个测点跨过零线','takeaway':'乙点与基准齐平。甲点偏低，丙点偏高。','script':'请先看乙点的零值，再核对甲和丙的符号。纵轴单位是毫米。','refs':[b],'layout':'研究简报',
       'exhibit':{'type':'chart','path':'readings.csv','category':'点位','series':['偏差 (mm)'],'label':'实测偏差 (mm)'}},
      {'headline':'外推需要新的点位','takeaway':'这三个读数只能描述本次测量。','script':'当前结论适用于三处点位。新的测量区域需要重新校准并取得同期记录。','refs':[c],'layout':'研究简报',
       'context':[{'text':'当前覆盖范围为三个点位、一次测量。','ref':c}],'question':'结果能覆盖其他区域吗？','answer':'现有记录只含三个测点。','answer_ref':c}]}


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
