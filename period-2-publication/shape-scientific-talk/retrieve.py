"""Rank original passages using phrase matches and English words or Chinese character pairs."""
import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import re
import unicodedata
from casework import read

def normalize(value):
    return ' '.join(unicodedata.normalize('NFKC',str(value)).casefold().split())

def tokens(value):
    terms=set()
    for word in re.findall(r'[\u3400-\u9fff]+|[^\W_]+',normalize(value)):
        latin=re.findall(r'[a-z0-9]+',word)
        terms.update(latin)
        for run in re.findall(r'[\u3400-\u9fff]+',word):
            terms.update([run] if len(run)==1 else (run[n:n+2] for n in range(len(run)-1)))
    return terms

def search(entries,query,file=None,limit=8):
    if not query.strip() or limit<1:raise ValueError('Supply a query and a positive limit.')
    docs=[x for x in entries if file is None or x['source']==file]
    terms=tokens(query)
    if not terms:return []
    frequencies=Counter();by_file=defaultdict(list);records=[]
    for n,item in enumerate(docs):
        found=tokens(item['text']) & terms
        frequencies.update(found);by_file[item['source']].append(n);records.append(found)
    weights={t:1+math.log((len(docs)+1)/(frequencies[t]+1)) for t in terms}
    ordered=[];positions={n:j for members in by_file.values() for j,n in enumerate(members)}
    key=normalize(query)
    for n,(item,hits) in enumerate(zip(docs,records)):
        if not hits:continue
        phrase=key in normalize(item['text'])
        score=sum(weights[t] for t in hits)*(2 if phrase else 1)/(1+0.08*math.log1p(len(item['text'])))
        ordered.append((-score,n,hits))
    out=[]
    for _,n,hits in sorted(ordered)[:limit]:
        item=docs[n];group=by_file[item['source']];j=positions[n];raw=item['text']
        positions_in_text=[normalize(raw).find(t) for t in hits]
        start=max(0,min((p for p in positions_in_text if p>=0),default=0)-85) if len(raw)>460 else 0
        out.append({'file':item['source'],'loc':item['location'],'id':item['id'],'quote':raw[start:start+460],
                    'matched_terms':sorted(hits),'nearby_locs':[docs[k]['location'] for k in group[max(0,j-1):j+2] if k!=n]})
    return out

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('query');p.add_argument('--work',type=Path,default=Path('/app/work'))
    p.add_argument('--file');p.add_argument('--limit',type=int,default=8);a=p.parse_args()
    print(json.dumps(search(read(a.work/'sources.json')['sources'],a.query,a.file,a.limit),ensure_ascii=False,indent=2))
