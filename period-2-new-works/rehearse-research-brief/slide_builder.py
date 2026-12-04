"""Create a source-bound talk, with native content and an auditable time budget."""
from fractions import Fraction
from io import BytesIO
from pathlib import Path
import math,re
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR,PP_ALIGN
from pptx.enum.shapes import PP_PLACEHOLDER
from pptx.util import Inches,Pt
from sources import write,master_name

TITLE_TYPES={PP_PLACEHOLDER.TITLE,PP_PLACEHOLDER.CENTER_TITLE,PP_PLACEHOLDER.VERTICAL_TITLE}
BODY_TYPES={PP_PLACEHOLDER.BODY,PP_PLACEHOLDER.OBJECT,PP_PLACEHOLDER.SUBTITLE,PP_PLACEHOLDER.VERTICAL_BODY}
FOOTERS={PP_PLACEHOLDER.FOOTER,PP_PLACEHOLDER.DATE,PP_PLACEHOLDER.SLIDE_NUMBER}
SPOKEN=re.compile(r'[\u3400-\u9fff]|[A-Za-z0-9]+(?:[-.][A-Za-z0-9]+)*')

def selector(prs,choice=None):
    if choice is None:return prs.slide_layouts[5]
    if isinstance(choice,list) and len(choice)==2:
        a,b=choice
        if type(a) is int and type(b) is int and a>=0 and b>=0:
            return prs.slide_masters[a].slide_layouts[b]
        named=[l for m in prs.slide_masters if master_name(m)==a for l in m.slide_layouts if l.name==b]
    else:named=[l for m in prs.slide_masters for l in m.slide_layouts if l.name==choice]
    if len(named)!=1:raise ValueError('Choose a unique layout name or identify its master and layout.')
    return named[0]

def clear_pages(prs):
    ids=prs.slides._sldIdLst
    for page in list(ids):
        prs.part.drop_rel(page.rId);ids.remove(page)

def pts(prs,box):
    x,y,w,h=box
    if x<0 or y<0 or w<=0 or h<=0 or x+w>1.001 or y+h>1.001:raise ValueError('Slide box outside original layout.')
    return [round(s*u) for s,u in zip(box,(prs.slide_width,prs.slide_height)*2)]

def native_text(page,prs,name,box,value,size,bold=False,color='203846'):
    shape=page.shapes.add_textbox(*pts(prs,box));shape.name=name
    frame=shape.text_frame;frame.clear();frame.word_wrap=True
    frame.margin_top=frame.margin_bottom=Pt(2)
    frame.margin_left=frame.margin_right=Pt(2)
    for i,line in enumerate(str(value).splitlines()):
        p=frame.paragraphs[0] if i==0 else frame.add_paragraph();p.text=line
        p.font.size=Pt(size);p.font.bold=bold;p.font.color.rgb=RGBColor.from_string(color)
        p.space_after=Pt(4)
    return shape

def occupied(shape):
    return [int(v) for v in (shape.left,shape.top,shape.width,shape.height)] if shape is not None and all(v is not None for v in (shape.left,shape.top,shape.width,shape.height)) else None

def citation_label(location):
    if 'page' in location:return 'p. '+str(location['page'])
    if 'line' in location:
        a=location['line'];b=location['end']
        return f'L{a}' if a==b else f'L{a}–{b}'
    return ' '.join(str(location[k]) for k in ('sheet','row','column') if k in location)

def area(prs,page):
    x0,y0,x1,y1=.060,.235,.940,.865
    title=occupied(page.shapes.title)
    if title:y0=max(y0,(title[1]+title[3])/prs.slide_height+.022)
    for item in page.slide_layout.placeholders:
        if item.placeholder_format.type in FOOTERS and occupied(item):
            loc=item.top/prs.slide_height
            if .72<loc<.98:y1=min(y1,loc-.016)
    if y1-y0<.23:raise ValueError('The named template leaves too little room for projected evidence.')
    return x0,y0,x1,y1

def clocks(story,total,target):
    units=[len(SPOKEN.findall(str(s.get('script',''))+' '+str(s.get('transition','')))) for s in story]
    floors=[max(1,math.ceil(b*60/target)) for b in units] if target else [1]*len(story)
    requested=[s.get('seconds') for s in story]
    if any(v is not None and (type(v) is not int or v<floor) for v,floor in zip(requested,floors)):
        raise ValueError('An assigned page is shorter than the supplied rehearsal pace permits.')
    if total is None:total=sum(v if v is not None else floor for v,floor in zip(requested,floors))
    durations=[v if v is not None else floor for v,floor in zip(requested,floors)]
    free=[i for i,v in enumerate(requested) if v is None];remain=total-sum(durations)
    if type(total) is not int or remain<0 or (not free and remain):raise ValueError('The page budgets and actual spoken material do not fit the requested time.')
    if free:
        weights=[max(1,units[k]) for k in free]
        quota=[Fraction(remain*v,sum(weights)) for v in weights]
        integers=[int(v) for v in quota]
        order=sorted(range(len(free)),key=lambda j:(-(quota[j]-integers[j]),j))
        for j in order[:remain-sum(integers)]:integers[j]+=1
        for j,i in enumerate(free):durations[i]+=integers[j]
    elapsed=0;result=[]
    for i,(secs,words,minimum) in enumerate(zip(durations,units,floors),1):
        result.append({'slide':i,'start':elapsed,'end':elapsed+secs,'spoken_units':words,'minimum_seconds':minimum,'supplied_rate':target})
        elapsed+=secs
    return result

def original_crop(page,prs,opts,box,ledger,n):
    import fitz
    src=ledger.path(opts['file']);number=opts['page'];rect=fitz.Rect(opts['rect'])
    with fitz.open(src) as doc:
        if not 1<=number<=len(doc):raise ValueError('Figure locator uses physical pages starting at 1.')
        target=doc[number-1]
        if rect.is_empty or not target.rect.contains(rect):raise ValueError('The original crop is outside that PDF page.')
        render=min(5.0,2600/max(rect.width,rect.height))
        pix=target.get_pixmap(matrix=fitz.Matrix(render,render),clip=rect,alpha=False)
    ref=dict(opts['source'])
    if ref['file']!=opts['file'] or ref.get('page')!=number:
        raise ValueError('A figure crop needs the caption on the same original page.')
    ledger.add(ref,f'slide:{n}:figure')
    x,y,w,h=pts(prs,box);ratio=min(w/pix.width,h/pix.height);bw=round(pix.width*ratio);bh=round(pix.height*ratio)
    img=page.shapes.add_picture(BytesIO(pix.tobytes('png')),x+(w-bw)//2,y+(h-bh)//2,bw,bh)
    img.name=opts.get('label','Original figure')
    return {'file':opts['file'],'physical_page':number,'crop_points':list(rect),'shape_id':img.shape_id}

def small_table(page,prs,table,box,ledger,number):
    cols,rows=ledger.rows(table['file'],table.get('sheet'),table.get('header',1));rows=dict(rows)
    selected=table['columns'];indices=table['rows']
    if not selected or not indices or not set(selected).issubset(cols):raise ValueError('Pick the table’s original columns and rows.')
    if len(selected)>5 or len(indices)>8:raise ValueError('Select a small projected table and preserve the complete data separately.')
    result=[selected]
    for i in indices:
        row=[]
        for col in selected:
            cell=rows[i][col]
            row.append(str(cell) if cell is not None and str(cell).strip() else '—')
            ledger.cell(table['file'],i,col,f'slide:{number}:table',cell,table.get('sheet'),table.get('header',1))
        result.append(row)
    shape=page.shapes.add_table(len(result),len(selected),*pts(prs,box))
    for i,row in enumerate(result):
        for j,value in enumerate(row):
            cell=shape.table.cell(i,j);cell.text=value;cell.vertical_anchor=MSO_ANCHOR.MIDDLE
            cell.fill.solid();cell.fill.fore_color.rgb=RGBColor.from_string('245D6F' if i==0 else ('E8F0F3' if i%2 else 'F5F8FA'))
            for p in cell.text_frame.paragraphs:
                p.font.size=Pt(16);p.font.bold=(i==0)
                p.font.color.rgb=RGBColor.from_string('FFFFFF' if i==0 else '24323F')
                if j:p.alignment=PP_ALIGN.CENTER
    return {'file':table['file'],'rows':indices,'columns':selected,'shape_id':shape.shape_id}

def observed_chart(page,prs,spec,box,ledger,n):
    from pptx.chart.data import CategoryChartData
    from pptx.enum.chart import XL_CHART_TYPE,XL_TICK_LABEL_POSITION
    data=CategoryChartData()
    cols,entries=ledger.rows(spec['file'],spec.get('sheet'),spec.get('header',1))
    selected=dict(entries)
    rows=spec.get('rows',list(selected))
    label=spec['category'];series=spec['series']
    data.categories=[str(selected[i][label]) for i in rows]
    values={}
    for column in series:
        vals=[]
        for i in rows:
            original=selected[i][column]
            v=float(original) if original is not None and str(original).strip() else None
            if v is not None and not math.isfinite(v):raise ValueError('An original chart observation is not finite.')
            vals.append(v)
            ledger.cell(spec['file'],i,column,f'slide:{n}:chart',original,spec.get('sheet'),spec.get('header',1))
            ledger.cell(spec['file'],i,label,f'slide:{n}:label',selected[i][label],spec.get('sheet'),spec.get('header',1))
        data.add_series(column,vals);values[column]=vals
    shape=page.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED,*pts(prs,box),data);chart=shape.chart
    chart.has_title=True;chart.chart_title.text_frame.text=spec['title'];chart.has_legend=len(series)>1
    chart.value_axis.tick_labels.font.size=Pt(11)
    chart.category_axis.tick_labels.font.size=Pt(12);chart.category_axis.tick_label_position=XL_TICK_LABEL_POSITION.LOW
    chart.value_axis.has_major_gridlines=False
    for i,item in enumerate(chart.series):
        fill=item.format.fill;fill.solid();fill.fore_color.rgb=RGBColor.from_string(['2D6D7D','A05636','547B62'][i%3])
    return {'file':spec['file'],'rows':rows,'values':values,'shape_id':shape.shape_id}

def build(profile,plan,ledger,out):
    original=plan.get('template')
    prs=Presentation(ledger.path(original)) if original else Presentation()
    if not original:prs.slide_width=Inches(40/3);prs.slide_height=Inches(7.5)
    clear_pages(prs)
    story=plan['slides']
    if not story or plan.get('slide_count',len(story))!=len(story):raise ValueError('The visible page count differs from the case.')
    target=plan.get('pace')
    if target is not None and (type(target) is not int or target<=0):raise ValueError('Pace must be positive spoken units per minute.')
    timings=clocks(story,plan.get('duration_seconds'),target)
    mapping=[];notes=['# Speaker notes','']
    for i,item in enumerate(story,1):
        refs=item['sources']
        if not refs:raise ValueError(f'Page {i} needs an original evidence location.')
        citations=[ledger.add(r,f'slide:{i}:claim') for r in refs]
        page=prs.slides.add_slide(selector(prs,item.get('layout')))
        title=page.shapes.title
        if title is not None:
            title.text=item['title']
            if not original:
                title.left,title.top,title.width,title.height=pts(prs,[.06,.049,.88,.135])
                for p in title.text_frame.paragraphs:
                    p.alignment=PP_ALIGN.LEFT;p.font.bold=True;p.font.size=Pt(28);p.font.color.rgb=RGBColor.from_string('203846')
        else:native_text(page,prs,'Title',[.06,.05,.87,.125],item['title'],27,True)
        area_box=area(prs,page);x,y,r,b=area_box
        kind=next((k for k in ('figure','table','chart') if k in item),None)
        panel=None
        if kind:
            native_text(page,prs,'Claim',[x,y+.03,(r-x)*.315,b-y-.06],item['claim'],21,color='203846')
            box=[x+(r-x)*.345,y,(r-x)*.655,b-y]
            panel={'figure':original_crop,'table':small_table,'chart':observed_chart}[kind](page,prs,item[kind],box,ledger,i)
        else:
            native_text(page,prs,'Claim',[x,y+.034,r-x,b-y-.05],item['claim'],30 if len(item['claim'])<97 else 23)
        footer=' · '.join(dict.fromkeys(Path(c['file']).stem+' '+citation_label(c['position']) for c in citations))
        native_text(page,prs,'Evidence location',[x,.905,r-x,.054],footer,11,color='435b66')
        timing=timings[i-1]
        oral='\n'.join(filter(None,[item.get('script'),item.get('transition')]))
        extra='\n'.join(filter(None,[item.get('scope'),item.get('question'),item.get('response')]))
        note=f"{timing['start']}–{timing['end']} s\n"+'\n\n'.join(x for x in (oral,extra,footer) if x)
        page.notes_slide.notes_text_frame.text=note
        notes.extend([f"## {i} · {item['title']}",'',note,''])
        mapping.append({'slide':i,'layout':page.slide_layout.name,'claim':item['claim'],'panel':panel,'sources':citations,'timing':timing})
    prs.save(out/'presentation.pptx')
    write(out/'slides-map.json',{'audience':plan.get('audience'),'slides':mapping,'duration_seconds':timings[-1]['end']})
    write(out/'rehearsal.json',timings)
    (out/'speaker-notes.md').write_text('\n'.join(notes),encoding='utf-8')
    return {'editable':'presentation.pptx','page_count':len(story),'duration_seconds':timings[-1]['end'],'audience':plan.get('audience')}
