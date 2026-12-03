"""Draft source-led slides, scoped corrections and native master transfers."""
from collections import Counter
from fractions import Fraction
from pathlib import Path
import math,re
from pptx import Presentation
from source_draft import candidates,select_table,require_text,unique_refs,infer_title,normalized
from evidence import inside
from casework import read

def indexed(work,name):
    return [s for s in read(work/'sources.json')['sources'] if s['source']==name]

def locref(name,s,quote=None):
    return {'file':name,'loc':s['location'],'quote':quote or ' '.join(s['text'].split())[:150]}

def text_source(root,opts,suffixes):
    if opts.source:
        inside(root,opts.source);return opts.source
    names=[n for n in candidates(root,suffixes) if Path(n).name not in ('task.md','task.txt','provenance.txt','editorial-cards.tsv')]
    if len(names)!=1:raise ValueError('Select a single original document with --source. Candidates: '+', '.join(names))
    return names[0]

def duration(story,seconds):
    scheduled=[s for s in story if 'seconds' in s]
    if seconds is None:
        if scheduled and len(scheduled)!=len(story):raise ValueError('Supply a total duration or enter seconds for all agenda rows.')
        return sum(s['seconds'] for s in scheduled) if scheduled else None
    unscheduled=[s for s in story if 'seconds' not in s]
    available=seconds-sum(s['seconds'] for s in scheduled)
    if available<len(unscheduled) or not unscheduled and available:
        raise ValueError('Fixed agenda times do not fit the requested budget.')
    if not unscheduled:return seconds
    spoken=r'[\u3400-\u9fff]|[A-Za-z0-9]+(?:[-.][A-Za-z0-9]+)*'
    weights=[max(1,len(re.findall(spoken,' '.join((s.get('notes',''),s.get('transition','')))))) for s in unscheduled]
    shares=[Fraction((available-len(unscheduled))*w,sum(weights)) for w in weights]
    allocation=[1+int(v) for v in shares]
    order=sorted(range(len(shares)),key=lambda i:(-(shares[i]-int(shares[i])),i))
    for i in order[:available-sum(allocation)]:allocation[i]+=1
    for slide,sec in zip(unscheduled,allocation):slide['seconds']=sec
    return seconds

def story_plan(root,opts,story):
    if not story:raise ValueError('No supported content was located in the selected original.')
    if opts.pace is not None and read(Path(__file__).with_name('topic.json'))['mode']=='story':
        from pace_plan import allocate
        seconds=allocate(story,opts.seconds,opts.pace,opts.pause)
    else:
        seconds=duration(story,opts.seconds)
    plan={'title':infer_title(root,story[0]['title']),'slides':story,'slide_count':len(story),'sources':unique_refs([s['sources'][0] for s in story])}
    if seconds is not None:plan['duration_seconds']=seconds
    if opts.pace is not None:plan['pace']={'per_minute':opts.pace,'pause_seconds':opts.pause}
    if opts.audience:plan['audience']=opts.audience
    if opts.template:inside(root,opts.template);plan['template']=opts.template
    return plan

def sentence(text):
    return [q.strip() for q in re.split(r'(?<=[。！？])|(?<=[.!?])\s+(?=[A-Z0-9(])',text) if q.strip()]

def short_label(s,limit=85):
    if len(s)<=limit:return s
    piece=s[:limit-1]
    if ' ' in piece:piece=piece.rsplit(' ',1)[0]
    return piece.rstrip(' .，；,')+'…'

def paper(root,work,opts):
    from paper_index import scan
    name=text_source(root,opts,{'.pdf'});figs=scan(inside(root,name));idx=indexed(work,name)
    numbers=[int(x.strip()) for x in opts.pages.split(',')] if opts.pages else []
    labels=[normalized(x) for x in opts.figures.split(',')] if opts.figures else []
    if len(set(numbers))!=len(numbers) or len(set(labels))!=len(labels):raise ValueError('Duplicate page or figure selection.')
    if not numbers and not labels and len(figs)!=1:raise ValueError('Choose target figures with --figures or physical pages with --pages; found '+', '.join(f'{f["label"]} (p{f["page"]})' for f in figs[:35]))
    if labels:
        selected=[]
        for label in labels:
            matches=[f for f in figs if normalized(f['label']).replace('.','')==label.replace('.','') and (not numbers or f['page'] in numbers)]
            if len(matches)!=1:raise ValueError('Figure or table label is absent or ambiguous: '+label)
            selected+=matches
    elif numbers:
        selected=[]
        for n in numbers:
            hits=[f for f in figs if f['page']==n]
            if len(hits)!=1:raise ValueError(f'Page {n} has {len(hits)} caption candidates. Choose labels with --figures.')
            selected+=hits
    else:selected=figs
    boxes={}
    for v in opts.clip or []:
        left,sep,right=v.partition(':');b=[float(x) for x in right.split(',')]
        if not sep or len(b)!=4 or not all(math.isfinite(x) for x in b):raise ValueError('Use --clip PAGE:x0,y0,x1,y1 in PDF points.')
        boxes[int(left)]=b
    story=[];visits=[]
    for f in selected:
        page=f['page'];caption=' '.join(f['caption'].split());tag=f['label']
        content=re.sub(r'^\s*'+re.escape(tag)+r'\s*[.．:：)\-–]?\s*','',caption,flags=re.I)
        clauses=sentence(content);lead=clauses[0] if clauses else content
        search=[s for s in idx if s['location'].casefold()==f'p{page}/{tag}'.casefold()]
        if not search:
            fragment=' '.join(caption.split()[:5])
            search=[s for s in idx if s['location'].startswith(f'p{page}:') and fragment in ' '.join(s['text'].split())]
        if len(search)!=1:raise ValueError(f'Could not uniquely locate {tag} on source page {page}.')
        ref=locref(name,search[0],caption[:min(len(caption),120)] if caption[:min(len(caption),120)] in ' '.join(search[0]['text'].split()) else None)
        imgs=f['image_candidates_above'];crop=boxes.get(page) or (imgs[0] if len(imgs)==1 else None)
        if crop is None:raise ValueError(f'{tag} has {len(imgs)} image candidates. Inspect the source and supply --clip {page}:x0,y0,x1,y1.')
        from paper_story import sentences,subject,narrative,display
        discussion=narrative(idx,tag,page);refs=[ref];lead=sentences(content)[0]
        heading=subject(lead)
        if len(heading)>76:
            clauses=re.split(r',|;|，|；',heading)
            heading=clauses[0] if 8<=len(clauses[0])<=76 else tag+' · '+Path(name).stem
        detail=display(lead)
        if discussion:
            entry,quoted=discussion
            refs.append(locref(name,entry,quoted))
            detail=display(quoted) or detail
            note=quoted
        else:
            note=lead
        if not detail or detail.rstrip('.。').casefold()==heading.rstrip('.。').casefold():
            detail=next((display(c) for c in sentences(content)[1:] if 20<=len(c)<=162), '')
        note=' '.join(note.split())
        story.append({'title':heading,'title_box':[.06,.038,.88,.175],'title_font_pt':26,
                      'body':[detail] if detail else [],'body_font_pt':17,'body_box':[.055,.275,.29,.56],
                      'picture':{'file':name,'page':page,'clip_pt':crop,'box':[.369,.235,.595,.60],'id':tag},
                      'source_label':f'{tag} · {Path(name).stem} · p{page}','source_font_pt':11,
                      'notes':note,'caption_text':caption,'sources':refs})
        visits.append(f'{tag} — p{page}')
    return story_plan(root,opts,story),[name]+([opts.template] if opts.template else []),visits

def timed(root,work,opts):
    name=text_source(root,opts,{'.txt','.md','.tsv','.csv','.xlsx'});f=inside(root,name);story=[]
    if f.suffix.lower() in ('.txt','.md'):
        lines=f.read_text(encoding='utf-8-sig').splitlines();sections=[];current=None
        for n,raw in enumerate(lines,1):
            line=raw.strip()
            if not line or line.startswith('# '):continue
            if re.match(r'^#{2,4}\s+\S',line):
                current=[re.sub(r'^#+\s*','',line),n,[]];sections.append(current)
            elif current is not None:current[2].append((n,re.sub(r'^[-*]\s+','',line)))
        if not sections:raise ValueError('For a prose talk use original section headings (##) or an agenda table with titles and claims.')
        ix=indexed(work,name)
        def ref(n,text):
            found=[]
            for entry in ix:
                m=re.fullmatch(r'L(\d+)-(\d+)',entry['location'])
                if m and int(m[1])<=n<=int(m[2]) and text in ' '.join(entry['text'].split()):found.append(entry)
            if len(found)!=1:raise ValueError(f'Source text on line {n} is ambiguous.')
            return locref(name,found[0],text)
        for title,n,body in sections:
            if not body:raise ValueError('The original section has no text: '+title)
            refs=[ref(n,title)]+[ref(j,t) for j,t in body];notes='\n'.join(t for _,t in body)
            story.append({'title':short_label(title),'body':[short_label(t,110) for _,t in body[:3]],'notes':notes,'sources':unique_refs(refs),'source_label':f'{name} · L{n}–{body[-1][0]}'})
    else:
        from source_draft import Records
        t=Records(root,name,opts.sheet,opts.header_row);ti=t.col('title','heading','页标题','标题',required=True);cl=t.col('claim','finding','main_point','主张','结论',required=True);note=t.col('notes','备注','讲稿')
        spoken=t.col('spoken','口播','讲稿节选')
        more={'seconds':t.col('seconds','时长秒'),'transition':t.col('transition','过渡'),
              'qa':t.col('qa','questions','问答'),'role':t.col('role','页功能'),'layout':t.col('layout','版式')}
        for n,row in t.rows:
            tt=require_text(row[ti],'slide title');text=require_text(row[cl],'source claim');body_note=str(row[note]).strip() if note and row[note] else text
            refs=[t.ref(n,ti,row[ti]),t.ref(n,cl,row[cl])]+([t.ref(n,note,row[note])] if note and row[note] else [])
            item={'title':tt,'body':[text],'notes':body_note,'sources':refs,'source_label':name+' · '+refs[1]['loc']}
            if opts.pace is not None and spoken and row[spoken] and str(row[spoken]).strip():
                narration=str(row[spoken]).strip()
                item.update(notes=narration,reference_notes=body_note if body_note!=narration else '')
                refs.append(t.ref(n,spoken,row[spoken]))
            for key,col in more.items():
                if not col or row[col] is None or not str(row[col]).strip():continue
                value=str(row[col]).strip()
                if key=='seconds':
                    if isinstance(row[col],float) and row[col].is_integer():value=str(int(row[col]))
                    if not re.fullmatch(r'[1-9][0-9]*',value):raise ValueError(f'Agenda row {n} needs positive whole seconds.')
                    value=int(value)
                    item['seconds_origin']=t.ref(n,col,row[col])['loc']
                if key=='layout':
                    if not opts.template:raise ValueError('Supply the original deck defining the named layout.')
                    match=re.fullmatch(r'(\d+)/(\d+)',value)
                    if match:value={'master':int(match[1]),'index':int(match[2])}
                item[key]=value
                refs.append(t.ref(n,col,row[col]))
            story.append(item)
    inputs=[name]+([opts.template] if opts.template else [])
    if opts.evidence_table:
        from source_draft import Records
        et=Records(root,opts.evidence_table)
        if not 1<=opts.on_slide<=len(story) or not 1<=len(et.rows)<=7 or len(et.headers)>5 or opts.comparison:
            raise ValueError('Use one native evidence panel per slide and choose a small source table (up to 7 rows and 5 fields).')
        sl=story[opts.on_slide-1];inputs.append(et.name)
        sl['sources'].extend(et.header_ref(h) for h in et.headers)
        values=[et.headers]+[[str(r[h]).strip() if r[h] is not None and str(r[h]).strip() else '—' for h in et.headers] for _,r in et.rows]
        for n,row in et.rows:
            sl['sources'].extend(et.ref(n,h,row[h]) for h in et.headers if row[h] is not None and str(row[h]).strip())
        sl.update(table={'rows':values,'box':[.49,.26,.43,.54],'font_pt':16},body_box=[.06,.30,.37,.50],body_font_pt=20)
    if opts.comparison:
        from source_draft import Records
        if not 1<=opts.on_slide<=len(story) or not all((opts.category,opts.before,opts.after,opts.unit)):raise ValueError('A comparison requires its slide, category, before, after and unit.')
        ct=Records(root,opts.comparison)
        if ct.path.suffix.lower() not in ('.csv','.tsv'):raise ValueError('Use a CSV/TSV comparison table.')
        names=[opts.category,opts.before,opts.after]
        if not all(h in ct.headers for h in names):raise ValueError('Use the named original comparison columns.')
        sl=story[opts.on_slide-1]
        sl['sources'].extend(ct.header_ref(h) for h in names)
        sl.update(comparison={'file':ct.name,'category':names[0],'before':names[1],'after':names[2],'unit':opts.unit,'box':[.45,.26,.49,.55]},
                  body_box=[.06,.28,.35,.50],body_font_pt=19)
        inputs.append(ct.name)
    if opts.slide_count is not None and len(story)!=opts.slide_count:
        raise ValueError(f'Expected {opts.slide_count} slides based on the declared requirement, got {len(story)}.')
    if opts.references:
        from talk_evidence import attach
        inputs.extend(attach(root,work,story,opts.references))
    for sl in story:
        sl.update(title_box=[.06,.065,.88,.155],title_font_pt=27,source_font_pt=11)
        sl.setdefault('body_box',[.06,.33,.83,.43]);sl.setdefault('body_font_pt',31 if len(' '.join(sl['body']))<88 else 24)
    plan=story_plan(root,opts,story)
    if opts.template:plan['use_native_master_geometry']=True
    if opts.references:plan['presenter_guide']=True
    return plan,inputs,['Confirm audience, time and the evidence allocated to each page.']

def deck_names(root,opts,transfer=False):
    decks=candidates(root,{'.pptx'});template=opts.template
    if transfer and not template:
        hits=[n for n in decks if re.search('template|master|target|母版|模板',Path(n).stem,re.I)]
        if len(hits)==1:template=hits[0]
    other=[n for n in decks if n!=template]
    donor=opts.deck or (other[0] if len(other)==1 else None)
    if not donor or (transfer and not template) or donor==template:raise ValueError('Select the original --deck and a distinct --template for a master transfer.')
    inside(root,donor)
    if template:inside(root,template)
    return donor,template

def changes(root,work,opts):
    from decimal import Decimal
    t=select_table(root,opts,lambda t:t.col('old','原值') and t.col('new','新值'));donor,_=deck_names(root,opts);prs=Presentation(inside(root,donor))
    pg=t.col('page','slide','页码','页',required=True);old=t.col('old','原值',required=True);new=t.col('new','新值',required=True)
    target=t.col('target','对象类型');name=t.col('shape','shape_name','对象名');sid=t.col('shape_id','对象编号');rowcol=t.col('table_row','行');column=t.col('table_col','列');series=t.col('series','系列');category=t.col('category','类别')
    edits=[];charts=[];refs=[]
    def optional(row,k):return str(row[k]).strip() if k and row[k] is not None else ''
    for n,row in t.rows:
        page=int(require_text(row[pg],'slide number'))
        if not 1<=page<=len(prs.slides):raise ValueError(f'Correction row {n} names a nonexistent slide.')
        sl=prs.slides[page-1];a=require_text(row[old],'old value');b=require_text(row[new],'new value');kind=normalized(optional(row,target) or 'text')
        rs=[t.ref(n,old,row[old]),t.ref(n,new,row[new])];refs.extend(rs)
        if kind in ('notes','备注'):
            if not sl.has_notes_slide or a not in sl.notes_slide.notes_text_frame.text:raise ValueError('Original speaker note is missing on page '+str(page))
            edits.append({'slide':page,'target':'notes','old':a,'text':b,'sources':rs});continue
        hits=[]
        for sh in sl.shapes:
            if optional(row,name) and sh.name!=optional(row,name):continue
            if optional(row,sid) and str(sh.shape_id)!=optional(row,sid):continue
            if kind in ('chart','图表'):
                if sh.has_chart and any(s.name==optional(row,series) for s in sh.chart.series):hits.append((sh,None))
            elif kind in ('table','表格'):
                if not sh.has_table:continue
                for yy,rr in enumerate(sh.table.rows,1):
                    for xx,cell in enumerate(rr.cells,1):
                        if optional(row,rowcol) and yy!=int(optional(row,rowcol)):continue
                        if optional(row,column) and xx!=int(optional(row,column)):continue
                        if cell.text==a:hits.append((sh,[yy,xx]))
            elif kind in ('text','title','文字','标题'):
                if sh.has_text_frame and any(a in para.text for para in sh.text_frame.paragraphs):hits.append((sh,None))
            else:raise ValueError('Unknown correction target '+kind)
        if len(hits)!=1:raise ValueError(f'Correction row {n} matched {len(hits)} objects on slide {page}. Specify the object name or coordinates.')
        sh,cell=hits[0]
        if kind in ('chart','图表'):
            if not category or not series:raise ValueError('Name chart series and category.')
            before,after=Decimal(a),Decimal(b)
            if not before.is_finite() or not after.is_finite():raise ValueError('The chart correction requires finite numbers.')
            charts.append({'slide':page,'name':sh.name,'series':optional(row,series),'category':optional(row,category),'expect':float(before),'value':float(after),'sources':rs})
        else:
            edit={'slide':page,'shape_id':sh.shape_id,'old':a,'text':b,'sources':rs}
            if cell:edit['cell']=cell
            edits.append(edit)
    return {'title':infer_title(root,Path(donor).stem),'starting_deck':donor,'edits':edits,'chart_edits':charts,'sources':unique_refs(refs)},[t.name,donor],['Open the revised native chart/table cell, speaker note and one untouched page.']

def master(root,work,opts):
    donor,target=deck_names(root,opts,True);prs=Presentation(inside(root,donor));model=Presentation(inside(root,target));idx=indexed(work,donor);layouts=[];regions={};notes=[];refs=[]
    def family(shape):
        s=str(shape.placeholder_format.type).split(' (')[0]
        if s in ('TITLE','CENTER_TITLE'):return 'title'
        if s in ('OBJECT','BODY','VERTICAL_BODY','VERTICAL_OBJECT'):return 'body'
        return s
    def signature(shapes,usable=False):
        return Counter(family(s) for s in shapes if s.is_placeholder and family(s) not in ('FOOTER','DATE','SLIDE_NUMBER','HEADER') and (not usable or not s.has_text_frame or s.text.strip()))
    for n,slide in enumerate(prs.slides,1):
        need=signature(slide.shapes,True);options=[]
        for m,ma in enumerate(model.slide_masters):
            for l,layout in enumerate(ma.slide_layouts):
                have=signature(layout.placeholders)
                miss=sum((need-have).values());extra=sum((have-need).values());same=normalized(slide.slide_layout.name)==normalized(layout.name)
                options.append(((miss,not same,extra,m,l),layout.name,m,l))
        if not options:raise ValueError('Target template has no native layout.')
        _,name,m,l=min(options)
        from content_fit import TYPES,bbox
        chosen=model.slide_masters[m].slide_layouts[l]
        if any(p.placeholder_format.type in TYPES and bbox(p) for p in chosen.placeholders):
            regions[str(n)]='layout-body'
        else:regions[str(n)]='slide'
        layouts.append({'master':m,'index':l});notes.append(f'p{n} {slide.slide_layout.name} → {name}')
        hits=[s for s in idx if s['location'].startswith(f'ppt/slides/slide{n}.xml:')]
        if hits:refs.append(locref(donor,hits[0]))
    return {'title':infer_title(root,Path(donor).stem),'starting_deck':donor,'template':target,'layouts':layouts,'content_regions':regions,'sources':refs},[donor,target],notes

def draft(root,work,mode,opts):
    if mode=='paper':return paper(root,work,opts)
    if mode=='revise':return changes(root,work,opts)
    if mode=='story':return timed(root,work,opts)
    if mode=='template':return master(root,work,opts)
    raise ValueError('Unsupported presentation mode '+mode)
