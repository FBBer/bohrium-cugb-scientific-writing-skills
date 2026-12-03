"""Use spoken units, prescribed timings and an explicit rehearsal rate to plan one talk."""
from fractions import Fraction
from math import ceil
import re
from casework import write

SPOKEN=re.compile(r'[\u3400-\u9fff]|[A-Za-z0-9]+(?:[-.][A-Za-z0-9]+)*')

def count(slide):
    return len(SPOKEN.findall(' '.join((slide.get('notes',''),slide.get('transition','')))))

def allocate(slides,total,rate,pause):
    if rate<=0 or pause<0:raise ValueError('Use a positive spoken unit rate and a nonnegative pause duration.')
    if total is None:
        if not all('seconds' in s for s in slides):raise ValueError('Specify a total duration or provide all slide durations in the agenda.')
        total=sum(s['seconds'] for s in slides)
    needs=[max(1,ceil(count(s)*60/rate)+pause) for s in slides]
    for i,(s,minimum) in enumerate(zip(slides,needs),1):
        if 'seconds' in s and s['seconds']<minimum:
            raise ValueError(f'Slide {i} needs {minimum} s at the supplied rate and pause. Use an author-approved shorter spoken script or revise its duration.')
    used=sum(s.get('seconds',n) for s,n in zip(slides,needs))
    if used>total:raise ValueError(f'At least {used} s are needed at the supplied rate. The stated duration is {total} s.')
    free=[i for i,s in enumerate(slides) if 'seconds' not in s]
    if not free:
        if used!=total:raise ValueError('The source-assigned seconds do not add up to the requested duration.')
        return total
    weights=[max(1,count(slides[i])) for i in free]
    slack=total-used
    shares=[Fraction(slack*w,sum(weights)) for w in weights]
    extras=[int(v) for v in shares]
    order=sorted(range(len(shares)),key=lambda i:(-(shares[i]-extras[i]),i))
    for k in order[:slack-sum(extras)]:extras[k]+=1
    for i,extra in zip(free,extras):slides[i]['seconds']=needs[i]+extra
    return total

def save_run(sheet,timeline,plan,out):
    rate=plan['pace']['per_minute'];pause=plan['pace']['pause_seconds']
    rows=[]
    for slide,item in zip(sheet,timeline,strict=True):
        sec=item['end_s']-item['start_s'];units=count(slide)
        required=ceil(units*60/rate)+pause;maximum=max(0,(sec-pause)*rate//60)
        rows.append({'slide':item['slide'],'title':slide['title'],'start':item['start_s'],'end':item['end_s'],
                     'spoken_units':units,'minimum_seconds':required,'capacity_units':maximum,'reserve_seconds':sec-required})
    write(out/'pace-report.json',{'rate':rate,'pause_seconds_per_slide':pause,'total_seconds':timeline[-1]['end_s'],'rows':rows})
    lines=['# Rehearsal timings','',f'{rate} units/min · {pause} s reserved for a pause on each slide.','',
           '| Slide | Time | Units | Capacity | Seconds in reserve |','|---|---|---:|---:|---:|']
    for r in rows:lines.append(f"| {r['slide']} | {r['start']}–{r['end']} s | {r['spoken_units']} | {r['capacity_units']} | {r['reserve_seconds']} |")
    lines.extend(['','Only marked spoken notes and transitions count toward the budget. Supplementary speaker notes and citations are retained.',''])
    (out/'rehearsal-timings.md').write_text('\n'.join(lines),encoding='utf8')
