"""Small evidence panels rendered from the original record; coordinates and cell references remain editable."""
import csv, math
from evidence import inside
from casework import write
def extra_height(p,mode):
    if mode=='abstract' and p.get('inset'):return 165
    if mode=='apparatus' and p.get('procedure'):return 96
    return 0
def draw(svg,p,mode,root,out,x,y,w):
    from diagram import add,label,line,wrap
    if mode=='apparatus' and p.get('procedure'):
        items=p['procedure'];g=add(svg,'g',id='technical-route');label(g,x,y+15,p.get('route_title','技术路线'),17,weight='bold')
        step=w/len(items)
        for j,item in enumerate(items):
            xx=x+step*j
            if j:line(g,xx-20,y+45,xx-5,y+45,stroke='black',stroke_width=1.3,marker_end='url(#tip-arrow)')
            add(g,'circle',cx=xx+8,cy=y+45,r=5,fill='#347b80',stroke='black')
            for k,s in enumerate(wrap(item['label'],(step-42)/15)):label(g,xx+22,y+49+k*18,s,15)
    if mode=='abstract' and p.get('inset'):
        d=p['inset'];f=inside(root,d['file']);rows=[];g=add(svg,'g',id='data-evidence')
        with f.open(encoding='utf-8-sig',newline='') as stream:
            reader=csv.DictReader(stream,delimiter=d.get('delimiter',','))
            for r in reader:
                from table_audit import value
                a=float(r[d['x']]);raw=r[d['y']];kind,number=value(raw)
                if kind=='other':raise ValueError('A qualified observation needs an explicit plotting rule at row '+str(reader.line_num))
                b=float(number) if number is not None else None
                if not math.isfinite(a) or (b is not None and not math.isfinite(b)):raise ValueError('Nonfinite inset coordinate')
                rows.append((a,b,reader.line_num))
        valid=[b for a,b,row in rows if b is not None]
        if not rows or not valid:raise ValueError('No original numeric inset observations')
        xmin=min(a for a,b,row in rows);xmax=max(a for a,b,row in rows);lo=min(valid);hi=max(valid)
        left=x+82;right=x+w-28;top=y+34;bottom=y+111
        if hi==lo:lo-=.5;hi+=.5
        label(g,x,y+17,d['title'],17,weight='bold');line(g,left,top,left,bottom,stroke='black');line(g,left,bottom,right,bottom,stroke='black')
        label(g,left-9,top+5,format(hi,'g'),13,'end');label(g,left-9,bottom,format(lo,'g'),13,'end')
        label(g,x,top+43,d['ylabel'],13);label(g,(left+right)/2,bottom+33,d['xlabel'],14,'middle')
        for value,xx in [(xmin,left),(xmax,right)]:label(g,xx,bottom+16,format(value,'g'),12,'middle')
        old=None;mapping=[]
        missing=[r for r in rows if r[1] is None]
        for a,b,row in sorted(rows,key=lambda r:r[0]):
            if b is None:
                old=None;xx=left+(a-xmin)/(xmax-xmin or 1)*(right-left);ident=f'missing-row-{row}'
                if d.get('mark_missing') and len(missing)<=5:
                    tick=add(g,'g',id=ident);line(tick,xx,bottom-5,xx,bottom+4,stroke='#6d4b37',stroke_width=1.4)
                    label(tick,xx,top+12,d.get('missing_label','缺测')+' '+format(a,'g'),13,'middle',fill='#574032')
                mapping.append({'id':ident if d.get('mark_missing') and len(missing)<=5 else None,'file':d['file'],'row':row,'x':a,'y':None})
                continue
            xx=left+(a-xmin)/(xmax-xmin or 1)*(right-left);yy=bottom-(b-lo)/(hi-lo)*(bottom-top);ident=f'inset-row-{row}'
            if old:line(g,*old,xx,yy,stroke='#346887',stroke_width=2)
            add(g,'circle',id=ident,cx=xx,cy=yy,r=3.6,fill='#346887',stroke='black');old=(xx,yy);mapping.append({'id':ident,'file':d['file'],'row':row,'x':a,'y':b})
        write(out/'inset-data-map.json',mapping)
