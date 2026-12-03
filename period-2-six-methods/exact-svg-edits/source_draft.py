"""Draft from original records; keep source locations and protect human revisions."""
import argparse
import csv
import json
import os
import re
from pathlib import Path
from casework import read, write
from evidence import digest, inside

def normalized(value):
    return re.sub(r'[\s_\-]+','',str(value).strip()).casefold()

class Records:
    def __init__(self,root,name,sheet=None,header_row=1):
        self.path=inside(root,name)
        self.name=name
        self.sheet=None
        if self.path.suffix.lower()=='.xlsx':
            from openpyxl import load_workbook
            book=load_workbook(self.path,read_only=True,data_only=True)
            try:
                if not sheet and len(book.sheetnames)!=1:raise ValueError('Choose a worksheet with --sheet.')
                self.sheet=sheet or book.sheetnames[0]
                values=list(book[self.sheet].values)
            finally:book.close()
        elif self.path.suffix.lower() in ('.csv','.tsv'):
            with self.path.open(encoding='utf-8-sig',newline='') as stream:
                values=list(csv.reader(stream,delimiter='\t' if self.path.suffix.lower()=='.tsv' else ',',strict=True))
        else:raise ValueError('Select a CSV, TSV or XLSX table.')
        self.header_row=header_row
        if header_row<1 or len(values)<=header_row:raise ValueError('The selected table has no data rows.')
        self.headers=[str(x).strip() if x is not None else '' for x in values[header_row-1]]
        cleaned=[normalized(s) for s in self.headers]
        if not all(cleaned) or len(set(cleaned))!=len(cleaned):raise ValueError('The table has missing or ambiguous headers.')
        self.rows=[]
        for n,vals in enumerate(values[header_row:],header_row+1):
            if not any(x is not None and str(x).strip() for x in vals):continue
            if len(vals)!=len(cleaned):raise ValueError(f'{name} row {n} has a different width from its header.')
            self.rows.append((n,dict(zip(self.headers,vals))))
        if not self.rows:raise ValueError('The selected table has no usable rows.')

    def col(self,*aliases,required=False):
        expected={normalized(s) for s in aliases if s}
        matches=[h for h in self.headers if normalized(h) in expected]
        if len(matches)>1:raise ValueError('Multiple candidate columns: '+', '.join(matches))
        if required and not matches:raise ValueError('Missing column: '+str(aliases[0]))
        return matches[0] if matches else None

    def ref(self,n,col,value):
        index=self.headers.index(col)+1
        if self.sheet:
            from openpyxl.utils import get_column_letter
            quoted=self.sheet.replace(chr(39),chr(39)*2)
            loc=chr(39)+quoted+chr(39)+'!'+get_column_letter(index)+str(n)
        else:loc=f'R{n}:C{index}'
        return {'file':self.name,'loc':loc,'quote':str(value).strip()}

    def header_ref(self,col):return self.ref(self.header_row,col,col)
    def data_spec(self):return {'file':self.name,'header_row':self.header_row,**({'sheet':self.sheet} if self.sheet else {})}

def candidates(root,suffixes):
    return [p.relative_to(root).as_posix() for p in sorted(root.rglob('*')) if p.is_file() and not p.is_symlink() and not p.name.startswith(('.','~$')) and p.suffix.lower() in suffixes]

def select_table(root,opts,matches):
    if opts.source:return Records(root,opts.source,opts.sheet,opts.header_row)
    found=[]
    for name in candidates(root,{'.csv','.tsv','.xlsx'}):
        try:table=Records(root,name,opts.sheet,opts.header_row)
        except (ValueError,KeyError):continue
        if matches(table):found.append(table)
    if len(found)!=1:raise ValueError('Select the original table with --source. Matching tables: '+', '.join(t.name for t in found))
    return found[0]

def require_text(value,context):
    if value is None or not str(value).strip():raise ValueError('Missing '+context)
    return str(value).strip()

def unique_refs(refs):
    out=[];seen=set()
    for r in refs:
        key=(r['file'],r.get('loc'),r.get('quote'))
        if key not in seen:seen.add(key);out.append(r)
    return out

def arguments():
    pa=argparse.ArgumentParser(description='Generate a material-specific editable plan, review it, then run build.')
    pa.add_argument('--input',type=Path,default=Path('/input'))
    pa.add_argument('--work',type=Path,default=Path('/app/work'))
    pa.add_argument('--plan',type=Path,help='An unused path for the new plan. Defaults to work/plan.json.')
    for name in ['source','sheet','title','x','y','series','pair','condition','graph','edges','x-unit','unit','deck','template','audience','language','comparison','category','before','after','x-label','y-label','stages','evidence-table','original-svg']:
        pa.add_argument('--'+name)
    pa.add_argument('--header-row',type=int,default=1)
    pa.add_argument('--levels',nargs=2,metavar=('BASE','COMPARE'))
    pa.add_argument('--figures',help='Exact figure/table labels, separated by commas')
    pa.add_argument('--clip',action='append',help='Inspected paper region in physical points: PAGE:x0,y0,x1,y1')
    pa.add_argument('--pages',help='Ordered physical PDF pages, separated by commas')
    pa.add_argument('--seconds',type=int)
    pa.add_argument('--on-slide',type=int,default=1)
    pa.add_argument('--width-mm',type=float)
    pa.add_argument('--height-mm',type=float)
    pa.add_argument('--refresh',action='store_true',help='Replace a pristine earlier automatic draft.')
    return pa

def generate(root,work,mode,opts):
    root=Path(root).resolve();work=Path(work).resolve();work.mkdir(parents=True,exist_ok=True)
    path=opts.plan.resolve() if opts.plan else work/'plan.json'
    if path==root or root in path.parents:raise ValueError('Choose a draft path outside the original input.')
    meta=path.with_name(path.stem+'-draft-state.json')
    if path.exists():
        if not opts.refresh:raise ValueError('Existing plan preserved. Use --plan for a separate draft.')
        if not meta.is_file() or read(meta).get('plan_sha256')!=digest(path):raise ValueError('Edited plan preserved. Choose a separate --plan path.')
    # The source index supplies exact PDF/PPT text locations as well as table cells.
    from evidence import inspect
    inspect(root,work)
    case=read(root/'case.json')
    if mode in ('scheme','chart','pathway','apparatus','abstract'):from draft_figure import draft
    else:from draft_slides import draft
    if mode=='scheme' and opts.original_svg:
        if not opts.source:raise ValueError('Name the provided correction table with --source.')
        from svg_corrections import draft as edit
        plan,inputs,notes=edit(root,opts)
    else:plan,inputs,notes=draft(root,work,mode,opts)
    if opts.title:plan['title']=opts.title
    for k in ('width_mm','height_mm'):
        value=getattr(opts,k)
        if value is not None:
            if value<=0 or value>2000:raise ValueError('Set a positive physical dimension in mm.')
            plan[k]=value
    inputs=sorted(set(inputs));plan['_source_draft']={'files':{n:digest(inside(root,n)) for n in inputs},'case_id':case['case_id']}
    write(path,plan);write(meta,{'case_id':case['case_id'],'plan_sha256':digest(path),'inputs':inputs,'notes':notes})
    return {'case_id':case['case_id'],'plan':str(path),'input_files':inputs,'review':notes}

def verify(root,plan,case):
    state=plan.get('_source_draft')
    if state and (state['case_id']!=case['case_id'] or any(digest(inside(root,k))!=v for k,v in state['files'].items())):
        raise ValueError('The original materials changed. Redraft or reconcile the quoted fields before building.')

def infer_title(root,fallback):
    case=read(root/'case.json');v=case.get('title')
    if isinstance(v,str) and v.strip():return v.strip()
    task=root/'task.md'
    if task.is_file():
        first=next((l[2:].strip() for l in task.read_text(encoding='utf-8-sig').splitlines() if l.startswith('# ')),'')
        if first and len(first)<=110:return first
    return fallback

def answer(work,out,plan,report):
    """Describe the built deliverable using its reopened source ledger and numeric output mappings."""
    mode=read(Path(__file__).with_name('topic.json'))['mode']
    source_rows=[r for r in report['sources'] if r.get('match')=='located excerpt']
    original=list(dict.fromkeys((r['file'],r['loc'],r['quote']) for r in source_rows))
    product=report['product']['editable'];pdf=report['rendered'].get('pdf');findings=[]
    def number(v):return format(v,'.7g')
    if mode=='chart' and (out/'data-map.json').is_file():
        a=read(out/'data-map.json')
        if a.get('pairs'):
            levels=a['fields']['levels'];mean=a.get('mean_difference')
            if mean is not None:findings.append(f'{levels[1]} − {levels[0]} = {number(mean)} ({a.get("complete")} complete pairs, {plan.get("ylabel","")}).')
        elif a.get('marks'):
            xs=[r for r in a['marks'] if r.get('y') is not None]
            if xs:
                hi=max(xs,key=lambda r:r['y']);lo=min(xs,key=lambda r:r['y']);findings.append(f'{plan.get("ylabel","y")}: {number(lo["y"])}–{number(hi["y"])} ({len(xs)} measured rows).')
                findings+=['Minimum: '+str(lo['location'])+'; maximum: '+str(hi['location'])]
    elif mode in ('scheme','pathway','apparatus','abstract'):
        for edit in (report.get('changes') or {}).get('changes',[]) if isinstance(report.get('changes'),dict) else []:
            if edit.get('new'):findings.append(f'{edit["id"]}: {edit["old"]} → {edit["new"]}')
            for key,new in edit.get('attributes',{}).items():
                expected=edit.get('expected_attributes',{}).get(key)
                if expected is not None:findings.append(f'{edit["id"]} · {key}: {expected} → {new}')
        nodes={n['id']:n['label']+(' · '+n['qualifier'] if n.get('qualifier') else '') for n in plan.get('nodes',[])}
        for e in plan.get('edges',[])[:4]:
            relation=e.get('label') or plan.get('legend',{}).get(e.get('type'),e.get('type',''))
            findings.append(f'{nodes.get(e["from"],e["from"])} — {relation} — {nodes.get(e["to"],e["to"])}')
        if mode=='abstract' and (out/'inset-data-map.json').is_file():
            items=read(out/'inset-data-map.json');used=[r['y'] for r in items if r.get('y') is not None]
            if used:findings.insert(0,f'{plan["inset"].get("ylabel","y")}: {number(min(used))}–{number(max(used))}, n={len(used)}.')
    elif mode=='revise':
        a=report.get('changes') or {}
        if isinstance(a,dict):
            for e in a.get('chart_changes',[]):findings.append(f'P{e["slide"]} {e["series"]} / {e["category"]}: {e["old_cache"]} → {e["new"]}, {e["cell"]}.')
            for e in a.get('changes',[])[:4]:
                if 'old' in e:findings.append(f'P{e["slide"]}: {e["old"]} → {e["text"]}.')
    elif mode=='template':
        log=report.get('changes') or {};rows=log.get('slides',[]) if isinstance(log,dict) else []
        findings=[f'P{r["slide"]} → {r["layout"]}' for r in rows]
    else:findings=[f'P{j}: {s["title"]}'+(f' ({s["seconds"]} s)' if 'seconds' in s else '') for j,s in enumerate(plan.get('slides',[]),1)]
    result={'case_id':report['case_id'],'title':plan.get('title',''),'observed':findings,'sources':[{'file':f,'loc':l,'quote':q} for f,l,q in original],
            'editable':product,'pdf':pdf,'scope':plan.get('caption') or plan.get('answer',{}).get('scope','') if isinstance(plan.get('answer',{}),dict) else plan.get('caption',''),
            'unresolved':report['uncertainty']}
    write(work/'answer.json',result)
    body=['# '+result['title'],'',*findings,'',product]+([pdf] if pdf else [])
    if original:
        body+=['']+[f'{f} · {l} — {q[:200]}' for f,l,q in original[:4]]
    if result['scope']:body+=['',str(result['scope'])]
    if result['unresolved']:body+=['',*map(str,result['unresolved'])]
    (work/'answer.md').write_text('\n'.join(body)+'\n',encoding='utf-8')
