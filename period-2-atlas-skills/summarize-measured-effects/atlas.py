"""Inventory the actual case, create the editable output, and check its delivery contract."""
import argparse
import fcntl
import json
import os
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from materials import load_json,write_json,inside,digest,Originals,inventory
from preview import render

HERE=Path(__file__).resolve().parent


def run_engine(topic,plan,book,directory):
    if topic<=5 and 'edit_svg' in plan:
        from revise_svg import edit as make
    elif topic in (1,3,4) or (topic==5 and 'measurements' not in plan):
        from relationships import make
    elif topic in (2,5):
        from observations import make
    elif topic in (7,9) and plan.get('original_deck'):
        from native_office import make
    else:
        from talk import make
    return make(topic,plan,book,directory)


def contract_issues(contract,result):
    import jsonschema
    if not isinstance(contract,dict):return []
    if any(k in contract for k in ('type','properties','required','$schema','oneOf')):
        validator=jsonschema.validators.validator_for(contract)(contract)
        return [f'{"/".join(str(x) for x in e.absolute_path)} {e.message}'.strip() for e in validator.iter_errors(result)]
    required=contract.get('required_fields',[])
    return ['Missing '+k for k in required if isinstance(k,str) and k not in result]


def finalize(root,work,out,extra,strict):
    case=load_json(root/'case.json')
    manifest=load_json(work/'delivery.json')
    if manifest['case_id']!=case['case_id']:raise ValueError('Build the current case first.')
    for name,old in manifest['input_hashes'].items():
        if digest(inside(root,name))!=old:raise ValueError('Input changed: '+name)
    for name,old in manifest['files'].items():
        if digest(inside(out,name))!=old:raise ValueError('Delivered file changed: '+name)
    result={'case_id':manifest['case_id'],'status':'partial' if manifest['limits'] else 'success',
            'main_result':manifest['main'],'artifacts':list(manifest['files']),'sources':manifest['locations'],
            'uncertainty':manifest['limits'],'change_records':manifest['main'].get('edits',[])}
    allowed=case.get('output_contract',{})
    if isinstance(allowed,dict) and allowed.get('additionalProperties') is False:
        fields=set(allowed.get('properties',{})) | set(allowed.get('required',[]))
        result={k:v for k,v in result.items() if k in fields}
    if extra:
        overrides=load_json(extra)
        if overrides.get('case_id',case['case_id'])!=case['case_id']:
            raise ValueError('Additional fields referenced another case.')
        if manifest['limits'] and overrides.get('status')=='success':
            raise ValueError('The run still has unresolved rendering or evidence limitations.')
        result.update(overrides)
    errors=contract_issues(allowed,result)
    write_json(work/'contract-check.json',{'valid':not errors,'issues':errors})
    if errors:
        write_json(work/'candidate.json',result)
        (out/'result.json').unlink(missing_ok=True)
        if strict:raise ValueError('Output contract: '+' / '.join(errors)[:850])
    else:
        write_json(out/'result.json',result)
    return {'case_id':case['case_id'],'native':manifest['main']['file'],'status':result.get('status'),'issues':errors,'limits':manifest['limits']}


def produce(root,work,out,plan_path):
    case=load_json(root/'case.json')
    plan=load_json(plan_path)
    previous=load_json(work/'delivery.json') if (work/'delivery.json').is_file() else {}
    (work/'delivery.json').unlink(missing_ok=True)
    (out/'result.json').unlink(missing_ok=True)
    book=Originals(root)
    book.file('case.json')
    if (root/'task.md').is_file():book.file('task.md')
    with TemporaryDirectory(prefix='.building-',dir=out) as stage:
        stage=Path(stage)
        main=run_engine(load_json(HERE/'topic.json')['number'],plan,book,stage)
        file=inside(stage,main['file'])
        if not book.ledger:raise ValueError('The requested output needs an original scientific or editing location.')
        before=digest(file)
        limits=list(plan.get('limitations',[]));previews=None
        try:
            previews=render(file,stage,int(plan.get('dpi',300 if file.suffix=='.svg' else 150)))
            write_json(stage/'render-report.json',previews)
            if 'pages' in main and len(previews['pages'])!=main['pages']:limits.append('The native and rendered page counts differ.')
            if any(not p['selectable_text'] for p in previews['pages']):limits.append('A rendered page has no selectable text. Inspect its original.')
            for i,terms in enumerate(plan.get('visible_terms',[])):
                actual=''.join(previews['pages'][i]['selectable_text'].split())
                for term in terms:
                    if ''.join(str(term).split()) not in actual:limits.append(f'Page {i+1} cannot confirm projected term {term}.')
            if 'size_mm' in plan:
                for p in previews['pages']:
                    if any(abs(a-b)>.1 for a,b in zip(p['paper_mm'],plan['size_mm'])):
                        limits.append(f'Page {p["page"]} differs from the specified physical size.')
        except (ImportError,RuntimeError,OSError,ValueError) as err:
            limits.append('Preview export: '+str(err))
        if before!=digest(file):raise ValueError('The native master changed during PDF export.')
        book.recheck()
        write_json(stage/'evidence.json',book.ledger)
        write_json(stage/'rebuild-plan.json',plan)
        written={p.relative_to(stage).as_posix():digest(p) for p in sorted(stage.rglob('*')) if p.is_file()}
        for n,h in previous.get('files',{}).items():
            p=(out/n).resolve()
            if n not in written and p.is_relative_to(out) and p.is_file() and digest(p)==h:p.unlink()
        for n in written:
            dest=out/n;dest.parent.mkdir(parents=True,exist_ok=True)
            os.replace(stage/n,dest)
        write_json(work/'delivery.json',{'case_id':case['case_id'],'files':written,'main':main,'limits':limits,
                                        'input_hashes':book.used,'locations':book.ledger})


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['read','create','check'])
    parser.add_argument('--input',type=Path,default=Path('/input'))
    parser.add_argument('--work',type=Path,default=Path('/app/work'))
    parser.add_argument('--output',type=Path,default=Path('/app/output'))
    parser.add_argument('--plan',type=Path)
    parser.add_argument('--fields',type=Path)
    args=parser.parse_args();root,work,out=(p.resolve() for p in (args.input,args.work,args.output))
    if len({root,work,out})!=3 or root in work.parents or root in out.parents or work in root.parents or out in root.parents:
        raise ValueError('Give separate original, work and delivery locations.')
    work.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
    with (work/'make.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if args.action=='read':
            state=inventory(root);write_json(work/'originals.json',state)
            message={'case_id':state['case_id'],'original_files':[r['path'] for r in state['input_files']]}
        else:
            if args.action=='create':produce(root,work,out,args.plan or work/'design.json')
            message=finalize(root,work,out,args.fields,args.action=='check')
        print(json.dumps(message,ensure_ascii=False))
if __name__=='__main__':main()
