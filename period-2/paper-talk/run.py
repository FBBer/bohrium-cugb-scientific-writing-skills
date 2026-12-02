"""Index primary files and turn a case-specific plan into actual editable output."""
import argparse
import json
from pathlib import Path
from casework import read,write
from evidence import inspect
from exporting import export

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('stage',choices=['inspect','build'])
    p.add_argument('--input',type=Path,default=Path('/input'))
    p.add_argument('--work',type=Path,default=Path('/app/work'))
    p.add_argument('--output',type=Path,default=Path('/app/output'))
    p.add_argument('--plan',type=Path)
    a=p.parse_args()
    root,work,out=(x.resolve() for x in (a.input,a.work,a.output))
    if root in (work,out) or work==out or root in out.parents or root in work.parents:
        raise ValueError('Use separate input, workspace and output directories.')
    case=read(root/'case.json')
    if a.stage=='inspect':
        print(json.dumps(inspect(root,work),ensure_ascii=False));return
    mode=read(Path(__file__).with_name('topic.json'))['mode']
    plan=read(a.plan or work/'plan.json')
    if plan.get('starting_svg') and mode in ('scheme','chart','pathway','apparatus','abstract'):
        from svg_edit import build
    elif mode=='chart':from chart import build
    elif mode in ('scheme','pathway','apparatus','abstract'):from diagram import build
    else:from slides import build
    work.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
    product=build(plan,root,out,mode)
    rendered=export(out,product['editable'],plan)
    report={'case_id':case['case_id'],'product':product,'rendered':rendered}
    write(work/'build.json',report)
    print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':
    main()
