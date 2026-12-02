"""Validate located source snippets; scientific interpretation stays with the reader."""
import re
from pathlib import Path
from casework import read,write,validate
from evidence import digest,inside
def norm(s):return ' '.join(str(s).split())
def check_references(plan,root,work):
    index=read(work/'sources.json');notes=[];ledger=[];seen={}
    def check(ref):
        if not isinstance(ref,dict):return None,'Use a file, locator and excerpt or visual region.'
        key=(str(ref.get('file','')),str(ref.get('loc','')),str(ref.get('quote','')),str(ref.get('region','')))
        if key in seen:return seen[key]
        file,loc,raw,_=key
        try:path=inside(root,file)
        except ValueError as e:return None,str(e)
        excerpt=norm(raw)
        hits=[s for s in index['sources'] if s['source']==file and
              (not loc or loc==s['location'] or s['location'].startswith(loc+':')) and excerpt and excerpt in norm(s['text'])]
        if len(hits)==1:
            item={**ref,'loc':hits[0]['location'],'source_id':hits[0]['id'],'match':'located excerpt','sha256':digest(path)};res=item,None
        elif ref.get('region') and loc and not raw:
            region=ref['region']
            if not isinstance(region,list) or len(region)!=4 or not all(type(x) in (int,float) for x in region) or not(0<=region[0]<region[2]<=1 and 0<=region[1]<region[3]<=1):
                res=None,'Image region needs x0,y0,x1,y1 in [0,1].'
            else:
                res={**ref,'match':'visual region nominated; human or model inspection required','sha256':digest(path)},None
        else:res=None,f'{file} {loc}: {len(hits)} source passages matched. Check quote, page or record identity.'
        seen[key]=res;return res
    objects=[('document',plan)]+[(f'{key}/{obj.get("id",obj.get("title",i+1))}',obj) for key in ('nodes','edges','edits','slides','procedure','chart_edits','findings') for i,obj in enumerate(plan.get(key,[]))]
    if plan.get('reading_note'):objects.append(('reading_note',plan['reading_note']))
    for name,obj in objects:
        refs=obj.get('sources',[])
        if name!='document' and not refs:notes.append(f'{name}: supply evidence or identify it as an editorial/layout decision.');continue
        for ref in refs:
            item,error=check(ref)
            if error:notes.append(name+' — '+error)
            else:ledger.append({'object':name,**item})
    return ledger,list(dict.fromkeys(notes))
def finalize(case,summary,files,work,out,extra=None):
    extras=read(extra) if extra else {}
    if not isinstance(extras,dict) or extras.get('case_id',case['case_id'])!=case['case_id']:raise ValueError('Case fields must use the original case_id.')
    contract=case.get('output_contract',{})
    restricted=isinstance(contract,dict) and contract.get('additionalProperties') is False
    flaws=[f'Missing or changed artifact: {p}' for p,h in files.items() if not (out/p).is_file() or digest(out/p)!=h]
    defaults={'case_id':case['case_id'],'status':'partial' if summary['uncertainty'] or flaws else 'success',
              'artifacts':list(files),'sources':summary['sources'],'uncertainty':summary['uncertainty']+flaws,
              'main_result':summary['product'],'change_records':summary.get('changes',[])}
    if restricted:
        allowed=set(contract.get('properties',{}))|set(contract.get('required',[]))|{'case_id'}
        defaults={k:v for k,v in defaults.items() if k in allowed}
    result={**defaults,**extras,'case_id':case['case_id']}
    if 'uncertainty' in defaults and isinstance(result.get('uncertainty'),list):
        extra_notes=result['uncertainty']
        result['uncertainty']=list(summary['uncertainty'])+flaws+[note for note in extra_notes if note not in defaults['uncertainty']]
    # Preserve a case's custom status vocabulary. A known success label cannot erase an observed issue.
    status=result.get('status')
    validated_issues=summary['uncertainty']+flaws
    success_labels=('success','ok','complete','completed','pass','passed')
    if validated_issues and isinstance(status,str) and status.casefold() in success_labels:
        result['status']='partial'
    problems=validate(case,result)+flaws
    write(work/'contract-review.json',{'errors':problems,'scientific_review':summary['uncertainty']})
    write(work/'candidate.json',result)
    if problems:raise ValueError('Correct case-specific fields in --fields: '+' | '.join(problems))
    write(out/'result.json',result)
