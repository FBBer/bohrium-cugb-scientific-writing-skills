"""Apply only changed character spans so unchanged styled text keeps its original run."""
from difflib import SequenceMatcher
def replace_slots(slots,old,new):
    if not old:raise ValueError('Specify the nonempty original text.')
    whole=''.join(getattr(el,key) or '' for el,key in slots)
    if whole.count(old)!=1:raise ValueError('Original text is missing or ambiguous: '+old)
    offset=whole.index(old)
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
