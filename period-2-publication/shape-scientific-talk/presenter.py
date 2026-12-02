"""Allocate a shorter rehearsal time using the presenter's declared minima and produce page-by-page cues."""
import math
from casework import write,atomic_text

def allocate(full,limits,budget):
    if any(type(s)!=int or s<0 for s in [*full,*limits,budget]) or len(full)!=len(limits):
        raise ValueError('Use nonnegative integer seconds per slide.')
    if any(m>s for m,s in zip(limits,full)) or not sum(limits)<=budget<=sum(full):
        raise ValueError('The shortened target cannot satisfy the stated slide bounds.')
    slack=[s-m for s,m in zip(full,limits)];remaining=budget-sum(limits)
    if not sum(slack):return list(limits)
    quotients=[divmod(remaining*weight,sum(slack)) for weight in slack]
    out=[m+q for m,(q,remainder) in zip(limits,quotients)]
    for n in sorted(range(len(full)),key=lambda j:(-quotients[j][1],j))[:budget-sum(out)]:out[n]+=1
    return out

def clock(s):
    mins,sec=divmod(int(s),60)
    return f'{mins:02}:{sec:02}'

def make(out,plan):
    slides=plan.get('slides',[])
    if not slides:return
    full=[s.get('seconds',0) for s in slides]
    if not any(full):return
    profile=plan.get('short_talk')
    alt=allocate(full,profile['minimum_seconds'],profile['total_seconds']) if profile else None
    rows=[];regular=short=0
    for i,s in enumerate(slides):
        row={'slide':i+1,'title':s['title'],'regular':[regular,regular+full[i]],'say':s.get('notes',''),'transition':s.get('transition',''),
             'question':s.get('qa',''),'source':[{'file':r['file'],'loc':r.get('loc')} for r in s.get('sources',[])]}
        regular+=full[i]
        if alt:row['short']=[short,short+alt[i]];short+=alt[i]
        rows.append(row)
    write(out/'presenter-cues.json',{'normal_total':regular,'short_total':short if alt else None,'slides':rows})
    text=[]
    for row in rows:
        interval=lambda key:'–'.join(clock(s) for s in row[key])
        text.extend(['## '+str(row['slide'])+' · '+row['title'],'','完整 '+interval('regular')+('　简版 '+interval('short') if alt else ''),''])
        text.extend([x+'\n' for x in (row['say'],row['transition'],row['question']) if x])
    atomic_text(out/'presenter-cues.md','\n'.join(text)+'\n')
