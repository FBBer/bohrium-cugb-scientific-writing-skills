"""Generate independent teaching materials and the smallest runnable plan for this skill."""
import argparse,csv,json,os,subprocess,sys
from pathlib import Path


def save(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8')


def original(root,name,value):
    (root/name).write_text(value,encoding='utf8')


def lines(root,name,sentences):
    original(root,name,'\n'.join(sentences)+'\n')
    return [{'file':name,'line':i,'quote':s} for i,s in enumerate(sentences,1)]


def csvfile(root,name,header,values):
    with (root/name).open('w',encoding='utf8',newline='') as dst:
        out=csv.writer(dst)
        out.writerow(header)
        out.writerows(values)


def diagrams(root,form):
    if form=='apparatus':
        title='清水循环台架及压力采样'
        ns=[('tank','储水槽','供水',0,'tank'),('pump','循环泵','动力',1,'pump'),('gauge','压力表','监测',1,'gauge'),('pipe','观察管','试验段',2,None),('rec','读数记录','落盘',2,None)]
        es=[('tank','pump','flow','供水'),('pump','pipe','transport','清水'),('pipe','tank','return','回流'),('gauge','rec','signal','压力读数')]
    elif form=='mechanism':
        title='光照处理与幼叶观测'
        ns=[('light','光照处理','环境',0,None),('leaf','幼叶','叶片样本',1,None),('region','叶表观测区','叶片样本',1,None),('trace','记录开度','观察值',2,None)]
        es=[('light','leaf','flow','照明分组'),('leaf','region','contains','叶表区域'),('region','trace','association','同一观测')]
    else:
        title='洪水观测的两条证据链'
        ns=[('site','河道断面','现场',0,None),('stage','水尺','现场',0,None),('photo','定点影像','独立影像',1,None),('profile','水位记录','观测表',1,None),('match','时刻匹配','比对',2,None)]
        es=[('site','stage','contains','断面水尺'),('site','photo','flow','定点拍摄'),('stage','profile','flow','人工抄读'),('photo','match','evidence','影像时刻'),('profile','match','evidence','表中时刻')]
    csvfile(root,'nodes.csv',['id','label','zone','rank','kind'],ns)
    csvfile(root,'edges.csv',['from','to','type','label'],es)
    plan={'title':title,'nodes':'nodes.csv','edges':'edges.csv','caption':'教学用示例。原始清单定义了关系与分区。'}
    if form=='apparatus':
        csvfile(root,'method.csv',['step','label'],[(1,'加清水至记录液位'),(2,'运行并读取压力表'),(3,'停止后核对记录')])
        plan.update(procedure='method.csv',dimensions_mm=[180,120])
    return plan


def chart(root,form):
    data='conditions.csv'
    if form=='summary':
        csvfile(root,data,['id','phase','level'],[('A','基准',4),('A','复测',6),('B','基准',5),('B','复测',3),('C','基准',2),('C','复测',5)])
        desc,limit=lines(root,'method.txt',['三段水槽各做一次基准和一次复测。','仅用于静水教学样例。'])
        return {'title':'三段水槽的配对水位变化','data':{'file':data,'kind':'paired','pair':'id','condition':'phase','y':'level','levels':['基准','复测'],'unit':'mm'},
                'design':{'label':'实验设计','text':desc['quote'],'source':desc},'scope':{'label':'适用范围','text':limit['quote'],'source':limit}}
    csvfile(root,data,['time','reading','sd'],[(0,0,0.1),(1,2.5,.4),(2,'',None),(3,-.5,.2),(4,1.3,.7)])
    return {'title':'重复读数与缺测时段','data':{'file':data,'kind':'line','x':'time','y':'reading','error':'sd','error_meaning':'误差线是原始记录提供的标准差。','x_label':'时间 (min)','y_label':'仪表读数','unit':'mm'}}


def pack_deck(root,name,wide=False,donor=False):
    from pptx import Presentation
    from pptx.chart.data import CategoryChartData
    from pptx.enum.chart import XL_CHART_TYPE,XL_TICK_LABEL_POSITION
    from pptx.util import Inches,Pt
    p=Presentation()
    if wide:
        p.slide_width=Inches(40/3)
        p.slide_height=Inches(7.5)
        layout=p.slide_layouts[5]
        layout.name='院系报告'
        holder=layout.placeholders[0]
        holder.top=Inches(.5);holder.width=Inches(11.8);holder.height=Inches(.74)
        for paragraph in holder.text_frame.paragraphs:
            paragraph.font.size=Pt(30)
    if donor:
        sl=p.slides.add_slide(p.slide_layouts[5])
        sl.shapes.title.text='小流量测量'
        tx=sl.shapes.add_textbox(Inches(.9),Inches(1.47),Inches(3),Inches(.66));tx.name='Revision scope'
        par=tx.text_frame.paragraphs[0]
        run=par.add_run();run.text='最大';run.font.bold=True
        run=par.add_run();run.text='流量';run.font.italic=True
        tx.text_frame.add_paragraph().text='最大流量仍保留在背景说明。'
        values=CategoryChartData();values.categories=['上游','下游'];values.add_series('偏差',(-1,2))
        item=sl.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED,Inches(.9),Inches(2.15),Inches(4.6),Inches(3.45),values)
        item.name='Deviation chart';item.chart.category_axis.tick_label_position=XL_TICK_LABEL_POSITION.LOW
        table=sl.shapes.add_table(2,2,Inches(5.7),Inches(2.35),Inches(3.4),Inches(1.35));table.name='Native observations'
        for index,values in enumerate([('样点','偏差 (mm)'),('上游','−1')]):
            for col,value in enumerate(values):table.table.cell(index,col).text=value
        sl.notes_slide.notes_text_frame.text='备注保留原始口径。'
    p.save(root/name)


def slides(root,form):
    pack_deck(root,'template.pptx',wide=True)
    refs=lines(root,'observations.txt',['本次比较两台尺在六个时刻的读数差。','第一轮 2 mm，第二轮 0 mm，第三轮 −1 mm。','该摘要只比较这组仪器及观察时段。'])
    csvfile(root,'source.csv',['轮次','差值 (mm)'],[('第一次',2),('第二次',0),('第三次',-1)])
    p={'template':'template.pptx','audience':'水文实验组','pace':200,'duration_seconds':85,'slide_count':3,
       'slides':[
          dict(title='两台水尺是否一致？',claim='同一时刻比对两台尺的示值。',script='先明确观测目标，两台尺始终在同一时刻读数。',layout='院系报告',sources=[refs[0]],seconds=22,transition='接下来读三轮的原始差值。'),
          dict(title='三轮差值跨过零线',claim='读数差依次为 2、0、−1 mm。',script='第二轮读数相同。第三轮出现负差值，因此讲清减法方向。',layout='院系报告',sources=[refs[1]],
               table={'file':'source.csv','columns':['轮次','差值 (mm)'],'rows':[2,3,4]}),
          dict(title='结论适用于这组仪器',claim='结果只适用于本次仪器和观察时段。',script='现有记录可以说明这组仪器的差异，后续时段需要重新观测。',
               layout='院系报告',sources=[refs[2]],question='能外推到其他水尺吗？',response='没有其他仪器的同期观测。',scope=refs[2]['quote'])]}
    if form=='paper':
        import fitz
        with fitz.open() as d:
            page=d.new_page(width=600,height=500)
            page.insert_text((52,60),'Teaching report on repeat readings',fontsize=16)
            for i,y in enumerate([189,235,257]):
                x=94+95*i
                page.draw_rect(fitz.Rect(x,min(232,y),x+43,max(234,y)),color=(.2,.35,.4),fill=(.4,.65,.75))
                page.insert_text((x,284),['first','second','third'][i],fontsize=13)
            page.draw_line((60,233),(370,233))
            page.insert_text((54,330),'Figure 1. Observed gauge difference in millimetres.',fontsize=11)
            d.save(root/'teaching-paper.pdf')
        fig={'file':'teaching-paper.pdf','page':1,'quote':'Figure 1. Observed gauge difference in millimetres.'}
        p['slides'][1].pop('table')
        p['slides'][1]['figure']=dict(file='teaching-paper.pdf',page=1,rect=[49,172,381,298],source=fig,label='Figure 1')
        p['slides'][1]['sources'].append(fig)
    return p


def native(root,form):
    pack_deck(root,'original.pptx',donor=True)
    if form=='layout':
        pack_deck(root,'template.pptx',wide=True)
        return {'deck':'original.pptx','template':'template.pptx','layouts':['院系报告']}
    a,b,c=lines(root,'requests.txt',['第一段把最大流量改成实测流量。','原始纸表更正上游偏差为 −3 mm。','保留备注口径，在开头加上复核字样。'])
    return {'deck':'original.pptx','edits':[
       dict(slide=1,shape='Revision scope',kind='text',paragraph=1,old='最大流量',new='实测流量',source=a),
       dict(slide=1,shape='Deviation chart',kind='chart',series='偏差',category='上游',old=-1,new=-3,source=b),
       dict(slide=1,shape='Native observations',kind='table',cell=[2,2],old='−1',new='−3',source=b),
       dict(slide=1,kind='notes',old='备注保留',new='复核：备注保留',source=c)]}


def make(target,builder,form):
    root=target/'input'
    work=target/'work'
    root.mkdir(exist_ok=True,parents=True)
    work.mkdir(exist_ok=True,parents=True)
    if builder=='diagram':plan=diagrams(root,form)
    elif builder in ('chart','abstract'):plan=chart(root,form)
    elif builder in ('paper','talk'):plan=slides(root,form)
    else:plan=native(root,form)
    return root,work,plan


def prepare(target,builder,form,variant=None):
    root,work,plan=make(target,builder,form) if variant is None else variant(target,builder,form)
    case={'case_id':target.name,'output_contract':{'type':'object','additionalProperties':False,
           'properties':{'case_id':{'type':'string'},'status':{'const':'success'},'artifacts':{'type':'array','minItems':4},
                         'sources':{'type':'array','minItems':1},'uncertainty':{'type':'array'},'main_result':{'type':'object'},'change_records':{'type':'array'}},
           'required':['case_id','status','artifacts','sources','uncertainty','main_result','change_records']}}
    save(root/'case.json',case)
    if not (root/'task.md').is_file():original(root,'task.md','依据本目录的教学原件产出可编辑成品和真实放映预览。\n')
    save(work/'plan.json',plan)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('--prepare-only',action='store_true')
    a=parser.parse_args()
    target=a.directory.resolve()
    if target.exists() and any(target.iterdir()):
        raise SystemExit('Select an empty directory for this teaching example.')
    parent=Path(__file__).resolve().parent
    mode=json.loads((parent/'profile.json').read_text(encoding='utf8'))
    prepare(target,mode['builder'],mode['form'])
    if not a.prepare_only:
        for step in ('inspect','build','finish'):
            subprocess.run([sys.executable,str(parent/'run.py'),step,'--input',str(target/'input'),
                            '--work',str(target/'work'),'--output',str(target/'output')],check=True)


if __name__=='__main__':
    main()
