"""Match a paper's discussion of a figure to one native PDF text block and its original page."""
import re
import unicodedata

def blocks(path):
    import fitz
    with fitz.open(path) as doc:
        for number,page in enumerate(doc,1):
            for block in page.get_text('blocks',flags=fitz.TEXTFLAGS_TEXT):
                if len(block)>6 and block[6]!=0:continue
                raw=unicodedata.normalize('NFKC',block[4])
                value=' '.join(re.sub(r'(?<=[A-Za-z])-\n(?=[a-z])','',raw).split())
                if value:yield f'p{number}/block{int(block[5])+1}',value

def sentences(text):
    protected=re.sub(r'\b(Figs?|figs?|Fig|fig|et al|e\.g|i\.e|Dr|Sect|Tab|No)\.(?=\s)',lambda m:m[0][:-1]+'\u2024',text)
    return [v.replace('\u2024','.').strip() for v in re.split(r'(?<=[.!?。！？])\s+(?=[A-Z0-9(\u3400-\u9fff])|(?<=[。！？])(?=\S)',protected) if v.strip()]

def narrative(index,label,page):
    number=re.search(r'\d+[a-z]?',label,re.I)
    if not number:return None
    prefix=r'(?:Fig(?:ure)?s?|图)' if re.search('fig|图',label,re.I) else r'(?:Tables?|Tab|表)'
    target=re.compile(r'(?<![A-Za-z])'+prefix+r'\.?\s*'+re.escape(number[0])+r'(?![\da-z])',re.I)
    picks=[]
    for entry in index:
        m=re.fullmatch(r'p(\d+)/block\d+',entry['location']);para=entry['text']
        if not m or not target.search(para) or re.match(r'^(?:Fig(?:ure)?\.?|Table|图|表)\s*\d+\s*[.:：]',para,re.I):continue
        for s in sentences(para):
            if not target.search(s) or not 32<=len(s)<=390 or not (s[0].isupper() or '\u3400'<=s[0]<='\u9fff'):continue
            if not any(c.isalpha() for c in s[:5]) or s.count('(')!=s.count(')') or re.search(r'https?://|©',s):continue
            stripped=target.sub('',s)
            if not re.search(r'[A-Za-z\u3400-\u9fff]{3}',stripped):continue
            score=3*bool(re.search(r'\d\s*(?:%|±|Gt|ppm|kg|mm|cm|°)',stripped))+2*bool(re.search(r'increas|decreas|amount|higher|lower|reach|mean |grew|declin|显著|增加|下降',s,re.I))
            score+=bool(re.search(r'\d',stripped))-int(len(s)>240)-int(bool(re.search(r'^(?:We |See |Figure|Table)',s)))
            picks.append(((score,-abs(int(m[1])-page),-len(s)),entry,s))
    if not picks:return None
    _,entry,s=max(picks,key=lambda r:r[0]);return entry,s

def without_reference(text):
    s=re.sub(r'\s*\([^()]*?(?:Fig(?:ure)?\.?|Table|图|表)\s*\d+[^()]*\)','',text,flags=re.I)
    return s.strip().rstrip(' .;，。')

def subject(caption):
    value=re.sub(r'^\([a-zA-Z]\)\s*','',caption)
    value=re.sub(r'^(?:Schematic (?:representation|diagram) of (?:the )?|Illustration of (?:the )?)','',value,flags=re.I)
    parts=re.split(r';|，|,\s+(?=including|averaged|presented|based|showing|where|with)|\s+caused by\b',value,flags=re.I)
    title=parts[0].strip().rstrip(' .，。')
    return title[:1].upper()+title[1:]

def display(line,maxlen=172):
    clean=without_reference(line)
    if len(clean)<=maxlen:return clean+'.' if clean and clean[-1].isascii() else clean
    clauses=re.split(r';\s+|,\s+(?=including|with an|accounting for|as compared|distributed|despite|while|whereas|which|with |presented|where |although|but )',clean,flags=re.I)
    if 20<=len(clauses[0])<=maxlen:return clauses[0].rstrip(' .')+'.'
    return ''
