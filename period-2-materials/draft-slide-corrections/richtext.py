"""Apply only changed character spans so unchanged styled text keeps its original run."""
from difflib import SequenceMatcher
def occurrences(text,old):
    if not old:raise ValueError('Specify the nonempty original text.')
    offsets=[];start=0
    while (match:=text.find(old,start))!=-1:
        offsets.append(match);start=match+len(old)
    return offsets

def locate(texts,old,paragraph=None,occurrence=None):
    if paragraph is not None and (type(paragraph) is not int or not 1<=paragraph<=len(texts)):
        raise ValueError('The named paragraph is outside this text frame.')
    if occurrence is not None and (type(occurrence) is not int or occurrence<1 or paragraph is None):
        raise ValueError('An occurrence needs an exact paragraph and a positive index.')
    if occurrence is not None:
        candidates=occurrences(texts[paragraph-1],old)
        if len(candidates)<occurrence:raise ValueError('The specified occurrence is absent in the named paragraph.')
        return paragraph-1,candidates[occurrence-1]
    found=[(i,j) for i,text in enumerate(texts) if paragraph is None or i==paragraph-1 for j in occurrences(text,old)]
    if len(found)!=1:raise ValueError(f'Expected one exact match, found {len(found)}. Specify the paragraph and occurrence.')
    return found[0]

def replace_slots(slots,old,new,offset=None):
    whole=''.join(getattr(el,key) or '' for el,key in slots)
    if offset is None:_,offset=locate([whole],old)
    if not old or whole[offset:offset+len(old)]!=old:raise ValueError('The scoped text no longer matches the original.')
    edits=[v for v in SequenceMatcher(None,old,new,autojunk=False).get_opcodes() if v[0]!='equal']
    for _,a,b,c,d in reversed(edits):
        begin=offset+a;end=offset+b;replacement=new[c:d];pos=0
        for j,(el,key) in enumerate(slots):
            text=getattr(el,key) or '';stop=pos+len(text)
            if begin==end:
                if pos<begin<=stop or (begin==0 and j==0):
                    at=begin-pos;setattr(el,key,text[:at]+replacement+text[at:]);break
            elif pos<end and stop>begin:
                setattr(el,key,text[:max(0,begin-pos)]+(replacement if pos<=begin<stop else '')+text[max(0,end-pos):])
            pos=stop
