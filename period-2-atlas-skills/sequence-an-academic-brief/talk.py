"""Create an editable academic talk from page-level claims, original exhibits and the actual template."""
from decimal import Decimal
from fractions import Fraction
from io import BytesIO
from pathlib import Path
import math,re
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE,XL_TICK_LABEL_POSITION
from pptx.enum.shapes import PP_PLACEHOLDER
from pptx.enum.text import PP_ALIGN,MSO_ANCHOR
from pptx.util import Inches,Pt
from materials import write_json

TITLES={PP_PLACEHOLDER.TITLE,PP_PLACEHOLDER.CENTER_TITLE,PP_PLACEHOLDER.VERTICAL_TITLE}
FOOTERS={PP_PLACEHOLDER.FOOTER,PP_PLACEHOLDER.DATE,PP_PLACEHOLDER.SLIDE_NUMBER}
TEXT_WORDS=re.compile(r'[\u3400-\u9fff]|[A-Za-z0-9]+(?:[.,-][A-Za-z0-9]+)*')


def layout_for(ppt,name):
    layouts=[(m,lo) for m in ppt.slide_masters for lo in m.slide_layouts]
    if name is None:return ppt.slide_layouts[5] if len(ppt.slide_layouts)>5 else ppt.slide_layouts[0]
    if isinstance(name,list) and len(name)==2:
        a,b=name
        if isinstance(a,int) and isinstance(b,int) and min(a,b)>=0:return ppt.slide_masters[a].slide_layouts[b]
        found=[lo for m,lo in layouts if (m._element.cSld.get('name') or '')==a and lo.name==b]
    else:found=[lo for _,lo in layouts if lo.name==name]
    if len(found)!=1:raise ValueError('Choose the actual unique template layout or identify its master.')
    return found[0]


def box(ppt,rect):
    x,y,w,h=rect
    if not all(math.isfinite(v) for v in rect) or min(x,y)<0 or min(w,h)<=0 or x+w>1.002 or y+h>1.002:
        raise ValueError('A projected object lies outside the supplied canvas.')
    return tuple(round(k*n) for k,n in zip(rect,(ppt.slide_width,ppt.slide_height)*2))


def textbox(ppt,page,name,rect,text,size,ink='233c48',bold=False,fill=None):
    shape=page.shapes.add_textbox(*box(ppt,rect));shape.name=name
    if fill:
        shape.fill.solid();shape.fill.fore_color.rgb=RGBColor.from_string(fill)
    frame=shape.text_frame;frame.clear();frame.word_wrap=True
    frame.margin_top=Pt(5 if fill else 1);frame.margin_bottom=Pt(1)
    frame.margin_left=Pt(9 if fill else 1);frame.margin_right=Pt(5 if fill else 1)
    for i,value in enumerate(str(text).splitlines()):
        para=frame.paragraphs[0] if i==0 else frame.add_paragraph()
        para.text=value;para.font.size=Pt(size);para.font.bold=bold;para.font.color.rgb=RGBColor.from_string(ink)
        para.space_after=Pt(4)
    return shape


def choose_region(ppt,slide):
    y0=.202;bottom=.892
    title=slide.shapes.title
    if title is not None and title.top is not None and title.height is not None:
        y0=max(y0,(title.top+title.height)/ppt.slide_height+.018)
    for p in slide.slide_layout.placeholders:
        if p.placeholder_format.type in FOOTERS and p.top is not None and p.top>ppt.slide_height*.75:
            bottom=min(bottom,p.top/ppt.slide_height-.018)
    if bottom-y0<.24:raise ValueError('Use another supplied layout with an available content area.')
    return .067,y0,.865,bottom-y0


def schedule(pages,seconds,pace):
    if pace is not None and (type(pace) is not int or pace<=0):raise ValueError('Speaking rate must be a positive integer.')
    counts=[len(TEXT_WORDS.findall(p['script']+' '+p.get('transition',''))) for p in pages]
    floor=[max(1,math.ceil(v*60/pace)) if pace else 1 for v in counts]
    fixed=[p.get('seconds') for p in pages]
    if any(n is not None and (type(n) is not int or n<f) for n,f in zip(fixed,floor)):raise ValueError('Page time is too short for the spoken script.')
    values=[n if n is not None else f for n,f in zip(fixed,floor)]
    if seconds is None:seconds=sum(values)
    free=[i for i,v in enumerate(fixed) if v is None];budget=seconds-sum(values)
    if type(seconds) is not int or budget<0 or (budget and not free):raise ValueError('The requested duration and per-page budgets disagree.')
    if free:
        weights=[max(1,counts[i]) for i in free];quotas=[Fraction(budget*w,sum(weights)) for w in weights]
        assigned=[int(x) for x in quotas]
        for j in sorted(range(len(free)),key=lambda j:(int(quotas[j])-quotas[j],j))[:budget-sum(assigned)]:assigned[j]+=1
        for idx,a in zip(free,assigned):values[idx]+=a
    result=[];start=0
    for i,n in enumerate(values):
        result.append({'start':start,'stop':start+n,'seconds':n,'spoken_units':counts[i],'minimum_seconds':floor[i]})
        start+=n
    return result


def short_ref(entry):
    name=Path(entry['path']).stem;loc=entry['location']
    if 'page' in loc:return f"{name} · p. {loc['page']}"
    if 'line' in loc:return f"{name} · L{loc['line']}"+(f"–{loc['through']}" if loc['through']!=loc['line'] else '')
    if 'row' in loc:return f"{name} · {loc.get('sheet','')} R{loc['row']} {loc['column']}"
    return name+' '+loc.get('pointer','')


def projected(ppt,slide,spec,zone,book,i):
    kind=spec['type'];shape=None
    if kind=='figure':
        import fitz
        page=spec['page'];source=spec['caption']
        if source['path']!=spec['path'] or source['page']!=page:raise ValueError('Use the original caption on the same physical page as the figure.')
        ref=book.evidence(source,f'page/{i}/figure')
        with fitz.open(book.file(spec['path'])) as doc:
            pg=doc[page-1];r=fitz.Rect(spec['bbox'])
            if r.is_empty or not pg.rect.contains(r):raise ValueError('Figure bounds lie outside the original page.')
            f=min(5.0,2400/max(r.width,r.height));pix=pg.get_pixmap(matrix=fitz.Matrix(f,f),clip=r,alpha=False)
        x,y,w,h=box(ppt,zone);scale=min(w/pix.width,h/pix.height);a=round(pix.width*scale);b=round(pix.height*scale)
        shape=slide.shapes.add_picture(BytesIO(pix.tobytes('png')),x+(w-a)//2,y+(h-b)//2,a,b)
        shape.name=spec.get('label','Original paper figure')
        return {'type':kind,'ref':ref,'bbox':list(r),'shape_id':shape.shape_id,'label':shape.name}
    if kind=='table':
        cols=spec['columns'];rows=book.observations(spec,cols,f'page/{i}/table')
        if not rows or len(cols)>6 or len(rows)>9:raise ValueError('Choose a legible subset of the original table.')
        shape=slide.shapes.add_table(len(rows)+1,len(cols),*box(ppt,zone));shape.name='Source table';table=shape.table
        for j,values in enumerate([cols]+[[r[k] for k in cols] for _,r in rows]):
            for k,val in enumerate(values):
                c=table.cell(j,k);c.text='—' if val is None or str(val).strip()=='' else str(val)
                c.vertical_anchor=MSO_ANCHOR.MIDDLE;c.fill.solid()
                c.fill.fore_color.rgb=RGBColor.from_string('285f68' if j==0 else ('e0eeed' if j%2 else 'f5f8f7'))
                for p in c.text_frame.paragraphs:
                    p.font.size=Pt(15 if len(rows)>5 else 17);p.font.bold=(j==0)
                    p.font.color.rgb=RGBColor.from_string('ffffff' if j==0 else '203b42')
                    if k:p.alignment=PP_ALIGN.CENTER
        return {'type':kind,'path':spec['path'],'original_rows':[n for n,_ in rows],'shape_id':shape.shape_id}
    if kind!='chart':raise ValueError('Choose an actual figure, native table, or native chart.')
    category=spec['category'];fields=spec['series'];rows=book.observations(spec,[category,*fields],f'page/{i}/chart')
    data=CategoryChartData();data.categories=[str(r[category]) for _,r in rows]
    series={}
    for field in fields:
        vals=[]
        for _,v in rows:
            raw=v[field];n=float(raw) if raw is not None and str(raw).strip() else None
            if n is not None and not math.isfinite(n):raise ValueError('Only finite chart measurements can be projected.')
            vals.append(n)
        series[field]=vals;data.add_series(field,vals)
    chart_kind=XL_CHART_TYPE.LINE_MARKERS if spec.get('geometry')=='line' else XL_CHART_TYPE.COLUMN_CLUSTERED
    shape=slide.shapes.add_chart(chart_kind,*box(ppt,zone),data);shape.name='Editable observations'
    chart=shape.chart;chart.has_title=True;chart.chart_title.text_frame.text=spec['label']
    chart.has_legend=len(fields)>1;chart.category_axis.tick_label_position=XL_TICK_LABEL_POSITION.LOW
    chart.category_axis.tick_labels.font.size=Pt(12);chart.value_axis.tick_labels.font.size=Pt(12)
    chart.value_axis.has_major_gridlines=True
    for j,s in enumerate(chart.series):
        rgb=RGBColor.from_string(['337981','b56b41','69778f'][j%3])
        if chart_kind==XL_CHART_TYPE.LINE_MARKERS:s.format.line.color.rgb=rgb
        else:s.format.fill.solid();s.format.fill.fore_color.rgb=rgb
    return {'type':kind,'path':spec['path'],'original_rows':[n for n,_ in rows],'values':series,'shape_id':shape.shape_id}


def make(topic,plan,book,out):
    templ=plan.get('template')
    p=Presentation(book.file(templ)) if templ else Presentation()
    if not templ:p.slide_width=Inches(40/3);p.slide_height=Inches(7.5)
    for page_id in list(p.slides._sldIdLst):
        p.part.drop_rel(page_id.rId);p.slides._sldIdLst.remove(page_id)
    pages=plan['pages']
    if not pages or len(pages)!=plan.get('slide_count',len(pages)):raise ValueError('Supply the requested number of pages.')
    times=schedule(pages,plan.get('duration'),plan.get('pace'));mapping=[];notes=['# Speaker notes','']
    for i,s in enumerate(pages,1):
        refs=[book.evidence(r,f'page/{i}/claim') for r in s['refs']]
        if not refs:raise ValueError(f'Page {i} needs an original source.')
        layout=layout_for(p,s.get('layout'));page=p.slides.add_slide(layout)
        if templ:book.remember(f'page/{i}/layout',templ,{'master':layout.slide_master._element.cSld.get('name',''),'layout':layout.name},layout.name)
        title=page.shapes.title
        if title is None:textbox(p,page,'Page heading',[.065,.047,.87,.12],s['headline'],29,bold=True)
        else:
            title.text=s['headline']
            if not templ:
                title.left,title.top,title.width,title.height=box(p,[.064,.045,.875,.12])
                para=title.text_frame.paragraphs[0];para.font.size=Pt(28);para.font.bold=True
                para.font.color.rgb=RGBColor.from_string('21414a');para.alignment=PP_ALIGN.LEFT
        x,y,w,h=choose_region(p,page)
        panel=s.get('exhibit');extra=s.get('context');data=None
        if panel:
            textbox(p,page,'Page claim',[x,y+.045,w*.31,h*.70],s['takeaway'],20 if len(s['takeaway'])<85 else 17,bold=True)
            data=projected(p,page,panel,[x+w*.35,y+.004,w*.65,h*.9],book,i)
        else:
            textbox(p,page,'Page claim',[x,y+h*.19,w,.23],s['takeaway'],32 if len(s['takeaway'])<82 else 25,bold=True)
            if extra:
                for j,point in enumerate(extra):
                    refs.append(book.evidence(point['ref'],f'page/{i}/context'))
                detail='\n'.join(q['text'] for q in extra)
                estimated=sum(max(1,math.ceil(len(q['text'])/60)) for q in extra)
                depth=min(h*.42,.064+.045*estimated)
                textbox(p,page,'Supporting observations',[x,y+h*.58,w,depth],detail,19,fill='e8f2f0')
        citation='   ·   '.join(dict.fromkeys(short_ref(r) for r in refs))
        if panel and panel.get('label'):citation=panel['label']+'   ·   '+citation
        textbox(p,page,'Original locations',[x,.906,w,.05],citation,10,ink='3c5961')
        clock=times[i-1];oral=s['script']+('\n'+s['transition'] if s.get('transition') else '')
        note=f"{clock['start']}–{clock['stop']} s\n{oral}"
        for k in ['limit','question','answer']:
            if s.get(k):note+='\n'+s[k]
        if s.get('answer_ref'):refs.append(book.evidence(s['answer_ref'],f'page/{i}/answer'))
        note+='\n'+citation
        page.notes_slide.notes_text_frame.text=note
        notes.extend([f'## {i}. {s["headline"]}','',note,''])
        mapping.append({'page':i,'layout':layout.name,'claim':s['takeaway'],'references':refs,'exhibit':data,'timing':clock,'notes':note})
    path=out/'talk.pptx';p.save(path)
    if len(Presentation(path).slides)!=len(pages):raise ValueError('The reopened deck lost pages.')
    write_json(out/'page-evidence.json',{'audience':plan.get('audience'),'duration':times[-1]['stop'],'pages':mapping})
    (out/'notes.md').write_text('\n'.join(notes),encoding='utf8')
    return {'file':path.name,'pages':len(pages),'duration':times[-1]['stop'],'audience':plan.get('audience')}
