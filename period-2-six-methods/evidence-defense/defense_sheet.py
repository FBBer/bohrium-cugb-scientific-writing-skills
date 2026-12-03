"""Build a separate native backup deck from source-checked answers tied to the main slides."""
from pathlib import Path
from source_draft import Records,require_text,unique_refs
from casework import write

COLS=(
    ('slide','page','页码'),
    ('question','问题'),
    ('answer','答复','答案'),
    ('source','file','原始文件'),
    ('loc','位置','定位'),
    ('quote','原文')
)

def attach(root,work,story,name):
    from brief import build_brief
    from proof import check_references
    original=Records(root,name)
    cols=[original.col(*aliases,required=True) for aliases in COLS]
    build_brief(root,work)
    cards=[];files={name}
    for n,row in original.rows:
        page,q,a,file,loc,quote=[require_text(row[h],f'{h} on row {n}') for h in cols]
        page=int(page)
        if not 1<=page<=len(story):raise ValueError(f'Question row {n} points outside the main deck.')
        ref={'file':file,'loc':loc,'quote':quote}
        found,errors=check_references({'sources':[ref]},root,work)
        if len(found)!=1 or errors:raise ValueError('Question evidence could not be matched to the original. '+', '.join(errors))
        ref['loc']=found[0]['loc']
        orig=[original.ref(n,h,row[h]) for h in cols]
        files.add(file)
        cards.append({'slide':page,'question':q,'answer':a,'proof':ref,'sources':[ref,*orig]})
    for i,s in enumerate(story,1):
        for card in (c for c in cards if c['slide']==i):
            s['sources']=unique_refs(s['sources']+card['sources'])
            text=card['question']+'\n'+card['answer']
            s['qa']='\n\n'.join(filter(None,[s.get('qa'),text]))
    return cards,sorted(files)

def materialize(plan,root,out):
    from slides import build
    from exporting import export
    target=out/'defense';target.mkdir(exist_ok=True)
    backup=[]
    for card in plan['defense_questions']:
        ref=card['proof']
        title=card['question']
        source=f"{Path(ref['file']).stem} · {ref['loc']} · Main slide {card['slide']}"
        quote=ref['quote']
        visible=quote if len(quote)<=220 else quote[:217].rsplit(' ',1)[0]+'…'
        backup.append({'title':title,'title_box':[.065,.05,.87,.18],'title_font_pt':25 if len(title)<75 else 21,
                       'body':[card['answer']],'body_box':[.065,.25,.87,.25],'body_font_pt':23,
                       'evidence_card':visible,'source_label':source,'source_font_pt':12,'notes':quote,'sources':card['sources']})
    deck={'title':plan['title'],'slides':backup,'slide_count':len(backup),'audience':plan.get('audience')}
    product=build(deck,root,target,'story')
    export(target,product['editable'],deck)
    write(out/'defense-map.json',{'main_slides':len(plan['slides']),'questions':plan['defense_questions'],
        'editable':'defense/presentation.pptx','pdf':'defense/presentation.pdf'})
