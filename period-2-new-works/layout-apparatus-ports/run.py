"""Inspect actual materials, build with a case-specific plan, export, and verify the result contract."""
import argparse,fcntl,json,os,tempfile
from pathlib import Path
from xml.etree.ElementTree import ParseError
from sources import read,write,hash_of,locate_source_request,Ledger
from render import export

HERE=Path(__file__).resolve().parent
PROFILE=read(HERE/'profile.json')

def validate_schema(result,contract):
    import jsonschema
    if isinstance(contract,dict) and any(key in contract for key in ('properties','required','$schema','oneOf')):
        validator=jsonschema.validators.validator_for(contract)(contract)
        return [' / '.join(map(str,e.path))+(' · ' if e.path else '')+e.message for e in sorted(validator.iter_errors(result),key=lambda e:str(list(e.path)))]
    return []

def reply(case,record,fields):
    result={
        'case_id':case['case_id'],'status':'partial' if record['uncertainty'] else 'success',
        'artifacts':list(record['files']),'sources':record['sources'],'uncertainty':record['uncertainty'],
        'main_result':record['main_result'],'change_records':record['changes']
    }
    contract=case.get('output_contract',{})
    if fields:
        for key,value in read(fields).items():
            if key not in ('case_id','status','artifacts','sources','uncertainty'):result[key]=value
    if isinstance(contract,dict) and contract.get('additionalProperties') is False:
        allowed=set(contract.get('properties',{})) | set(contract.get('required',[]))
        result={k:v for k,v in result.items() if k in allowed}
    return result,validate_schema(result,contract)

def same_inputs(case,record,root):
    from sources import resolve
    if case['case_id']!=record['case_id']:raise ValueError('Run the current case before finalizing.')
    if any(hash_of(resolve(root,n))!=h for n,h in record['inputs'].items()):
        raise ValueError('The inputs have changed since they were built.')

def build(profile,plan,ledger,target):
    tool=profile['builder']
    if tool=='diagram':
        from diagram import build as create
    elif tool in ('chart','abstract'):
        from datafig import build as create
    elif tool in ('paper','talk'):
        from slide_builder import build as create
    else:
        from native import build as create
    return create(profile,plan,ledger,target)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',choices=['inspect','build','finish'])
    for key,default in [('input','/input'),('work','/app/work'),('output','/app/output')]:
        parser.add_argument('--'+key,type=Path,default=Path(default))
    parser.add_argument('--plan',type=Path)
    parser.add_argument('--fields',type=Path)
    a=parser.parse_args()
    root,work,out=(p.resolve() for p in (a.input,a.work,a.output))
    if root==work or root==out or out==work or root in work.parents or root in out.parents:
        raise ValueError('Use separate original, working and deliverable directories.')
    if a.stage=='inspect':
        z=locate_source_request(root)
        write(work/'inventory.json',z)
        print(json.dumps({'case_id':z['case_id'],'inventory':str(work/'inventory.json'),'files':[x['file'] for x in z['materials']]},ensure_ascii=False));return
    out.mkdir(exist_ok=True,parents=True)
    work.mkdir(exist_ok=True,parents=True)
    with (work/'run.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        produce(root,work,out,a)

def produce(root,work,out,a):
    case=read(root/'case.json')
    final=out/'result.json'
    if final.is_file():final.unlink()
    record=work/'build-report.json'
    if a.stage=='build':
        ledger=Ledger(root);plan=read(a.plan or work/'plan.json')
        with tempfile.TemporaryDirectory(prefix='.new-',dir=out) as td:
            stage=Path(td)
            try:
                details=build(PROFILE,plan,ledger,stage)
                raw=stage/details['editable']
                if not ledger.records:raise ValueError('Record at least one original scientific or editing location.')
                dpi=int(plan.get('dpi',300))
                if not 72<=dpi<=1200:raise ValueError('Use a preview DPI between 72 and 1200.')
                native_hash=hash_of(raw)
                review=[]
                try:
                    previews=export(raw,stage,dpi)
                    if not any(pg['selectable_characters'] for pg in previews['pages']):
                        review.append('No editable text is visible in the rendered PDF.')
                    if details.get('page_count') is not None and details['page_count']!=len(previews['pages']):
                        review.append('Native and rendered page counts differ.')
                    target=plan.get('dimensions_mm')
                    if target and len(previews['pages'])==1 and any(abs(round(float(out),2)-actual)>.06 for out,actual in zip(target,(previews['pages'][0]['width_mm'],previews['pages'][0]['height_mm']))):
                        review.append('Rendered page size differs from the requested millimetre dimensions.')
                    write(stage/'preview.json',previews)
                except (ImportError,RuntimeError,ValueError,OSError,ParseError) as e:
                    review.append('Preview export: '+str(e))
                ledger.unchanged()
                if hash_of(raw)!=native_hash:raise ValueError('Native file changed while previewing.')
                write(stage/'source-ledger.json',ledger.records)
                found={x.relative_to(stage).as_posix():hash_of(x) for x in sorted(stage.rglob('*')) if x.is_file()}
                if record.is_file():
                    for rel,h in read(record).get('files',{}).items():
                        prev=(out/rel).resolve()
                        if rel not in found and prev.is_relative_to(out) and prev.is_file() and hash_of(prev)==h:prev.unlink()
                for rel in found:
                    dest=out/rel;dest.parent.mkdir(exist_ok=True,parents=True);os.replace(stage/rel,dest)
                r={'case_id':case['case_id'],'main_result':details,'files':found,'sources':ledger.records,'uncertainty':review+plan.get('limitations',[]), 'changes':details.get('changes',[]),'inputs':ledger._hash}
                write(record,r)
            except BaseException:
                # Any earlier report belongs to a different build. Keep older artifacts for comparison.
                if record.is_file():record.unlink()
                raise
    r=read(record)
    same_inputs(case,r,root)
    if not all((out/n).is_file() and hash_of(out/n)==h for n,h in r['files'].items()):
        raise ValueError('A delivered file is missing or has changed since export.')
    result,issues=reply(case,r,a.fields)
    write(work/'contract-review.json',{'valid':not issues,'issues':issues})
    if issues:
        write(work/'candidate.json',result)
        if a.stage=='finish':raise ValueError('Case contract: '+', '.join(issues))
    else:write(final,result)
    print(json.dumps({'case_id':case['case_id'],'main_result':r['main_result'],'contract_issues':issues,'uncertainty':r['uncertainty']},ensure_ascii=False))

if __name__=='__main__':main()
