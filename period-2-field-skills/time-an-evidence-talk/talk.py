"""Build a timed, native slide sequence with visible evidence, transitions and answerable questions."""
from collections import Counter
from io import BytesIO
from fractions import Fraction
from pathlib import Path
import math,re
from pptx import Presentation
from pptx.chart.data import CategoryChartData,XyChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE,XL_TICK_LABEL_POSITION
from pptx.enum.text import PP_ALIGN,MSO_ANCHOR
from pptx.enum.shapes import PP_PLACEHOLDER
from pptx.util import Inches,Pt
from material import read_table,write
INK='183C46';ACCENT='2D747A';FAINT='E2EAE5'

def schedule(pages,total,speed):
    if type(total)!=int or total<=0 or not isinstance(speed,(float,int)) or speed<=0:raise ValueError('Use a positive talk duration and a source-appropriate speaking pace.')
    lines=[q['speech']+' '+q.get('transition','') for q in pages]
    words=[len(re.findall(r'[一-龥]|[A-Za-z0-9]+(?:[.-][A-Za-z0-9]+)*',s)) for s in lines]
    floors=[max(1,math.ceil(n*60/speed)) for n in words];durations=[s.get('seconds',lo) for s,lo in zip(pages,floors)]
    if any(type(k)!=int or k<f for k,f in zip(durations,floors)):raise ValueError('A set page duration is shorter than its spoken content.')
    free=[j for j,v in enumerate(pages) if 'seconds' not in v];remaining=total-sum(durations)
    if remaining<0 or (remaining and not free):raise ValueError('Page budgets cannot meet the requested talk duration.')
    if remaining:
        weights=[max(1,words[i]) for i in free];shares=[Fraction(remaining*w,sum(weights)) for w in weights]
        extra=[int(s) for s in shares]
        for k in sorted(range(len(free)),key=lambda k: -(shares[k]-extra[k]))[:remaining-sum(extra)]:extra[k]+=1
        for k,v in zip(free,extra):durations[k]+=v
    return [(n,m,k) for n,m,k in zip(durations,floors,words)]

def rgba(s):return RGBColor.from_string(s)
def addtext(page,rect,text,size,name,color=INK,bold=False):
    sh=page.shapes.add_textbox(*[int(x) for x in rect]);sh.name=name;fr=sh.text_frame;fr.word_wrap=True
    fr.margin_left=fr.margin_right=Pt(0);fr.margin_top=Pt(2);fr.margin_bottom=Pt(0)
    for j,line in enumerate(text.splitlines()):
        p=fr.paragraphs[0] if j==0 else fr.add_paragraph();p.text=line;p.font.size=Pt(size);p.font.bold=bold;p.font.color.rgb=rgba(color)
        p.space_after=Pt(5)
    return sh
def select_layout(ppt,which):
    if isinstance(which,list) and len(which)==2:return ppt.slide_masters[int(which[0])].slide_layouts[int(which[1])]
    ls=[l for m in ppt.slide_masters for l in m.slide_layouts if l.name==which]
    if len(ls)!=1:raise ValueError('Identify one real layout by name or by [master index, layout index].')
    return ls[0]

def evidence_panel(slide,r,visual,book,tag):
    typ=visual['type'];file=visual['file'];x,y,w,h=map(int,r)
    if typ=='paper_figure':
        import fitz
        ref=visual['ref'];book.cite(ref,'slide/'+str(tag)+'/figure-caption')
        pg=int(visual['page'])
        if ref['file']!=file or not ref['at'].split(':')[:2]==['PDF',str(pg)]:raise ValueError('Figure and caption must come from the indicated physical page.')
        with fitz.open(book.source_file(file)) as doc:
            page=doc[pg-1];bounds=fitz.Rect(visual['crop'])
            if bounds.is_empty or not page.rect.contains(bounds):raise ValueError('Source figure crop outside original page.')
            im=page.get_pixmap(clip=bounds,matrix=fitz.Matrix(3,3),alpha=False)
        ratio=min(w/im.width,h/im.height);dw=round(im.width*ratio);dh=round(im.height*ratio)
        sh=slide.shapes.add_picture(BytesIO(im.tobytes('png')),int(x+(w-dw)/2),int(y+(h-dh)/2),dw,dh)
        sh.name=visual.get('name','Source figure');return {'shape_id':sh.shape_id,'type':typ,'page':pg,'crop':list(bounds)}
    keys=visual['fields'];rr=list(read_table(book.root,visual,keys))
    if not rr:raise ValueError('Empty evidence panel.')
    for n,row,sheet in rr:book.row(file,sheet,n,row,f'slide/{tag}/exhibit')
    if typ=='table':
        if len(rr)>9 or len(keys)>6:raise ValueError('Use a legible subset of the table and locate the rest in notes.')
        shape=slide.shapes.add_table(len(rr)+1,len(keys),x,y,w,h);shape.name='Source values';tab=shape.table
        labels=visual.get('labels',keys)
        if len(labels)!=len(keys):raise ValueError('Column labels do not correspond to selected source fields.')
        for i,vals in enumerate([labels]+[[row[k] for k in keys] for _,row,_ in rr]):
            for c,val in enumerate(vals):
                cell=tab.cell(i,c);cell.text='—' if val is None or str(val).strip()=='' else str(val)
                cell.fill.solid();cell.fill.fore_color.rgb=rgba(ACCENT if i==0 else ('E6EFEB' if i%2 else 'F8FAF7'));cell.vertical_anchor=MSO_ANCHOR.MIDDLE
                p=cell.text_frame.paragraphs[0];p.font.color.rgb=rgba('FFFFFF' if i==0 else INK);p.font.bold=(i==0);p.font.size=Pt(15 if len(rr)>5 else 18)
                if c:p.alignment=PP_ALIGN.CENTER
    elif typ=='chart':
        numeric_axis=visual.get('kind')=='xy';nulls=visual.get('missing',['','NA','—'])
        if numeric_axis:data=XyChartData()
        else:
            data=CategoryChartData();data.categories=[str(row[keys[0]]) for _,row,_ in rr]
        for k in keys[1:]:
            values=[];series=data.add_series(k) if numeric_axis else None
            for _,row,_ in rr:
                s=row[k];v=None if s is None or str(s).strip() in nulls else float(s)
                if v is not None and not math.isfinite(v):raise ValueError('Chart contains a nonfinite number.')
                if numeric_axis:
                    xx=float(row[keys[0]])
                    if not math.isfinite(xx) or v is None:raise ValueError('An XY trajectory requires real x/y coordinates. Separate groups or explicitly show missing intervals.')
                    series.add_data_point(xx,v)
                values.append(v)
            if not numeric_axis:data.add_series(k,values)
        typobj=XL_CHART_TYPE.XY_SCATTER_LINES if numeric_axis else XL_CHART_TYPE.LINE_MARKERS if visual.get('kind')=='line' else XL_CHART_TYPE.COLUMN_CLUSTERED
        shape=slide.shapes.add_chart(typobj,x,y,w,h,data);shape.name='Editable source chart';chart=shape.chart
        chart.has_legend=len(keys)>2;chart.has_title=True;chart.chart_title.text_frame.text=visual['axis_title']
        chart.category_axis.tick_label_position=XL_TICK_LABEL_POSITION.LOW
        chart.category_axis.tick_labels.font.size=Pt(12);chart.value_axis.tick_labels.font.size=Pt(12)
        for j,ser in enumerate(chart.series):
            col=rgba([ACCENT,'A35B3F','697945'][j%3]);ser.format.line.color.rgb=col
            if typobj==XL_CHART_TYPE.COLUMN_CLUSTERED:ser.format.fill.solid();ser.format.fill.fore_color.rgb=col
    else:raise ValueError('Use a native table, chart, or verified original paper figure.')
    return {'type':typ,'shape_id':shape.shape_id,'fields':keys,'source_rows':[r[0] for r in rr]}

def build(plan,book,out):
    file=plan.get('template')
    ppt=Presentation(book.source_file(file)) if file else Presentation()
    if not file:ppt.slide_width=Inches(13.333);ppt.slide_height=Inches(7.5)
    for n in list(ppt.slides._sldIdLst):ppt.part.drop_rel(n.rId);ppt.slides._sldIdLst.remove(n)
    pages=plan['pages']
    if not pages or len(pages)!=plan['slide_count'] or not plan.get('audience'):raise ValueError('Bind the actual audience, count and duration.')
    t=schedule(pages,plan['seconds'],plan['units_per_minute']);order=[];md=[];elapsed=0;W=ppt.slide_width;H=ppt.slide_height
    for num,(s,(dt,floor,spoken)) in enumerate(zip(pages,t),1):
        lay=select_layout(ppt,s.get('layout',plan.get('layout',[0,5])));pg=ppt.slides.add_slide(lay)
        title=pg.shapes.title
        if title is not None:
            title.text=s['heading']
            if not file:title.left=int(.063*W);title.top=int(.055*H);title.width=int(.875*W);title.height=int(.15*H)
            title_bottom=(title.top+title.height)/H
        else:addtext(pg,[.068*W,.056*H,.86*W,.14*H],s['heading'],31,'Page heading',bold=True);title_bottom=.19
        start=max(.235,title_bottom+.035);bottom=.855
        for ph in lay.placeholders:
            if ph.placeholder_format.type in (PP_PLACEHOLDER.DATE,PP_PLACEHOLDER.FOOTER,PP_PLACEHOLDER.SLIDE_NUMBER) and ph.top and ph.top>.7*H:bottom=min(bottom,ph.top/H-.018)
        if bottom-start<.29:raise ValueError('No available body space in selected layout.')
        refs=[book.cite(q,f'slide/{num}/claim') for q in s['refs']]
        if not refs:raise ValueError('Claim requires a source location.')
        x=.065*W;y=start*H;body=(bottom-start)*H;pnl=s.get('visual');e=None
        if pnl:
            addtext(pg,[x,y+.09*body,.277*W,.68*body],s['claim'],23 if len(s['claim'])<82 else 19,'Scientific claim',bold=True)
            e=evidence_panel(pg,[.37*W,y,.56*W,body],pnl,book,num)
        else:
            addtext(pg,[x,y+.08*body,.86*W,.40*body],s['claim'],30 if len(s['claim'])<90 else 24,'Scientific claim',bold=True)
            if s.get('observation'):
                obs=s['observation'];refs.append(book.cite(obs['ref'],f'slide/{num}/observation'))
                addtext(pg,[x,y+.58*body,.80*W,.36*body],obs['text'],19,'Supporting observation',ACCENT)
        cue=s.get('transition','');answer=s.get('qa')
        loc='  ·  '.join(dict.fromkeys(Path(q['file']).stem+' / '+q['at'] for q in refs))
        addtext(pg,[x,min(.91,bottom+.029)*H,.85*W,.052*H],loc,11,'Original source locations','425B59')
        notes=f"{elapsed}–{elapsed+dt} s\n{s['speech']}"+('\n'+cue if cue else '')
        if answer:
            ar=book.cite(answer['ref'],f'slide/{num}/answer')
            notes+=f"\nQ. {answer['q']}\nA. {answer['a']}\n{ar['file']} / {ar['at']}"
        notes+='\n'+loc;pg.notes_slide.notes_text_frame.text=notes
        order.append({'page':num,'title':s['heading'],'claim':s['claim'],'layout':lay.name,'start':elapsed,'seconds':dt,'speech_minimum':floor,'spoken_units':spoken,'sources':refs,'visual':e})
        md.extend([f"## {num}. {s['heading']}",'',notes,'']);elapsed+=dt
    dest=out/'talk.pptx';ppt.save(dest);check=Presentation(dest)
    if len(check.slides)!=len(pages) or not all(s.has_notes_slide for s in check.slides):raise ValueError('Reopened presentation failed.')
    write(out/'page-map.json',{'audience':plan['audience'],'seconds':elapsed,'pages':order});(out/'speaker-notes.md').write_text('\n'.join(md),encoding='utf8')
    return dest
