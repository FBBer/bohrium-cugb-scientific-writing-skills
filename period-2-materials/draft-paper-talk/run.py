"""Index original inputs, realize a drawing or a deck, and validate genuine output."""
import argparse,json,os,tempfile
from pathlib import Path
from casework import read,write
from evidence import inspect,digest
from exporting import export
from proof import check_references,finalize
from brief import build_brief
from factcheck import review

def main():
    import sys
    if sys.argv[1:2]==['draft']:
        from source_draft import arguments,generate
        opts=arguments().parse_args(sys.argv[2:])
        mode=read(Path(__file__).with_name('topic.json'))['mode']
        print(json.dumps(generate(opts.input,opts.work,mode,opts),ensure_ascii=False));return
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',choices=['inspect','build','finish'])
    for option,default in [('input','/input'),('work','/app/work'),('output','/app/output')]:
        parser.add_argument('--'+option,type=Path,default=Path(default))
    parser.add_argument('--plan',type=Path);parser.add_argument('--fields',type=Path)
    a=parser.parse_args();root,work,out=[p.resolve() for p in (a.input,a.work,a.output)]
    if root in (work,out) or work==out or root in out.parents or root in work.parents:raise ValueError('Use separate input, workspace and output directories.')
    if a.stage=='inspect':
        operate(a,root,work,out)
    else:
        from build_state import operating
        with operating(work,out,a.stage):
            operate(a,root,work,out)

def operate(a,root,work,out):
    case=read(root/'case.json')
    if a.stage=='inspect':
        inspect(root,work)
        print(json.dumps(build_brief(root,work),ensure_ascii=False));return
    mode=read(Path(__file__).with_name('topic.json'))['mode'];work.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
    if a.stage=='finish':
        report=read(work/'build.json')
        from source_draft import verify
        verify(root,{'_source_draft':report.get('draft_inputs')},case)
        if case['case_id']!=report['case_id']:raise ValueError('Work and input case IDs differ.')
        finalize(case,report,report['files'],work,out,a.fields);print('Verified',out/'result.json');return
    from source_draft import arguments,generate,verify
    if not a.plan and not (work/'plan.json').exists():
        opts=arguments().parse_args([]);generate(root,work,mode,opts)
    plan=read(a.plan or work/'plan.json')
    verify(root,plan,case)
    if plan.get('starting_deck') and plan.get('template') and (plan.get('edits') or plan.get('chart_edits')):
        from compound_edit import build
    elif plan.get('starting_deck') and plan.get('chart_edits'):
        from chart_edit import build
    elif plan.get('starting_svg') and mode in ('scheme','chart','pathway','apparatus','abstract'):from svg_edit import build
    elif mode=='chart':from chart import build
    elif mode in ('scheme','pathway','apparatus','abstract'):from diagram import build
    else:from slides import build
    inspect(root,work)
    build_brief(root,work)
    sources,issues=check_references(plan,root,work)
    issues+=list(plan.get('uncertainty',[]))
    with tempfile.TemporaryDirectory(prefix='.render-',dir=out) as tmp:
        stage=Path(tmp);product=build(plan,root,stage,mode);rendered={}
        from annotation import annotate
        annotate(stage,product,plan,sources)
        from protection import audit as audit_protection
        issues.extend(audit_protection(root,stage,product,plan))
        try:rendered=export(stage,product['editable'],plan)
        except Exception as error:
            # Preserve the genuine editable draft and report the failing conversion.
            issues.append('Preview export: '+str(error))
            for invalid in stage.glob('*.pdf'):
                try:
                    import fitz
                    with fitz.open(invalid) as doc:ok=len(doc)>0
                except Exception:ok=False
                if not ok:invalid.unlink()
        if rendered:
            if plan.get('focus'):
                from focus import focus_pages
                focus_pages(stage/rendered['pdf'],stage,plan['focus'])
            if plan.get('press'):
                from print_proof import render_press
                render_press(stage/rendered['pdf'],stage,plan['press'])
            from page_proof import audit as audit_page
            issues.extend(audit_page(stage,rendered,plan))
            from visual import inspect_pdf,compare
            audit=inspect_pdf(stage/rendered['pdf']);comparisons=[]
            if plan.get('visual_compare',True) and (plan.get('starting_deck') or plan.get('starting_svg')):
                try:comparisons=compare(plan,root,stage,rendered)
                except Exception as ex:issues.append('Original/revised visual comparison: '+str(ex))
            for page in audit:
                if page['missing_glyph_candidates'] or page['low_contrast_text']:issues.append('Inspect rendered page '+str(page['page'])+' in visual-check.json.')
            write(stage/'visual-check.json',{'pages':audit,'comparisons':comparisons})
        if 'pages' in product and rendered and product['pages']!=len(rendered['pages']):issues.append('Slide/PDF page count mismatch.')
        issues.extend(review(plan,root,work,stage,product))
        changes=read(stage/'edit-log.json') if (stage/'edit-log.json').is_file() else []
        write(stage/'evidence.json',{'sources':sources,'uncertainty':issues,'case_id':case['case_id']})
        from filenames import relocate
        product,rendered=relocate(stage,plan.get('filenames',{}),product,rendered)
        from handover import inventory as index_delivery
        index_delivery(stage,read(Path(__file__).with_name('topic.json')),plan,product,rendered,issues)
        files={p.relative_to(stage).as_posix():digest(p) for p in sorted(stage.rglob('*')) if p.is_file()}
        if (work/'build.json').is_file():
            older=read(work/'build.json')
            if older.get('case_id')==case['case_id']:
                for old,hashed in older.get('files',{}).items():
                    target=(out/old).resolve()
                    if old not in files and target.is_relative_to(out) and target.is_file() and digest(target)==hashed:
                        target.unlink()
        for name in files:
            target=out/name;target.parent.mkdir(parents=True,exist_ok=True);os.replace(stage/name,target)
    report={'case_id':case['case_id'],'product':product,'rendered':rendered,'files':files,'sources':sources,'uncertainty':issues,'changes':changes}
    if plan.get('_source_draft'):report['draft_inputs']=plan['_source_draft']
    write(work/'build.json',report)
    finalize(case,report,files,work,out,a.fields)
    from source_draft import answer
    answer(work,out,plan,report)
    print(json.dumps({'case_id':case['case_id'],'product':product,'rendered':rendered,'review':issues},ensure_ascii=False))
if __name__=='__main__':main()
