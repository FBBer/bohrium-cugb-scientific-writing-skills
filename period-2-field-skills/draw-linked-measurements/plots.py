"""Draw data directly from observation rows, retaining missing pairs, units and point-to-cell mappings."""
from collections import defaultdict
from decimal import Decimal,InvalidOperation,ROUND_HALF_UP
import math,textwrap,unicodedata
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager,colors
from matplotlib.ticker import MaxNLocator
from material import read_table,write
DARK='#193d45';BLUE='#28737d';GREEN='#667f49';ORANGE='#a15c3e'
def fonts():
    chosen=['DejaVu Sans']
    for name in ('Noto Sans CJK SC','PingFang SC','Arial Unicode MS','WenQuanYi Zen Hei'):
        if any(f.name==name for f in font_manager.fontManager.ttflist):
            chosen.insert(0,name);break
    matplotlib.rcParams.update({'font.family':chosen,'svg.fonttype':'none','pdf.fonttype':42,'axes.unicode_minus':False,'font.size':9,'axes.labelcolor':DARK,'xtick.color':DARK,'ytick.color':DARK,'text.color':DARK})

def num(v,missing):
    if v is None or str(v).strip() in missing:return None
    try:n=Decimal(str(v).strip())
    except InvalidOperation as e:raise ValueError(f'Unrecognized numeric value {v!r}. Set missing codes to match the original.') from e
    if not n.is_finite():raise ValueError('Infinite measurement in source.')
    return n

def quantile(a,p):
    x=sorted(a);pos=Decimal(str(p))*(len(x)-1);lo=int(pos)
    return x[lo]+(pos-lo)*(x[min(lo+1,len(x)-1)]-x[lo])

def fmt(v):
    s=format(Decimal(v),'f')
    return s.rstrip('0').rstrip('.') if '.' in s else s

def wrapped(s,limit):
    out=[''];width=0
    import re
    for word in re.findall(r'[A-Za-z0-9]+(?:[-./][A-Za-z0-9]+)*\s*|\s+|.',s):
        w=sum(2 if unicodedata.east_asian_width(c) in 'WF' else 1 for c in word)
        if width and width+w>limit:out.append('');width=0
        out[-1]+=word if width else word.lstrip();width+=w
    return '\n'.join(x.rstrip() for x in out)

def axes(ax):
    ax.spines[['top','right']].set_visible(False);ax.spines[['left','bottom']].set_color('#8da09b')
    ax.grid(axis='y',color='#e0e8e5',linewidth=.65);ax.set_axisbelow(True);ax.tick_params(length=3,labelsize=8)

def data_plot(plan,book,out):
    fonts();w,h=map(float,plan['mm'])
    if min(w,h)<=0:raise ValueError('Set actual output dimensions.')
    fig=plt.figure(figsize=(w/25.4,h/25.4),facecolor='#fbfcf8')
    data=plan['data'];mode=plan['mode'];missing=set(str(v) for v in data.get('missing',['','NA','NaN','N/A','—']))
    keys=[data.get(q) for q in ('subject','x','y','lo','hi') if data.get(q)]
    if mode=='heat':keys.append(data['value'])
    rows=list(read_table(book.root,data,keys));markmap={};metrics={};unit=data.get('unit','')
    if not rows:raise ValueError('The selected input contains no data rows.')
    def source(n,r,sh,gid):
        entry=book.row(data['file'],sh,n,{k:r[k] for k in keys},gid)
        markmap.setdefault(gid,[]).append(entry)
    def claim(section):
        content=plan[section];book.cite(content['ref'],section);return content['text']
    is_abstract=plan.get('abstract',False)
    zh=any('\u3400'<=c<='\u9fff' for c in plan['title'])
    if is_abstract:
        design=claim('design');caveat=claim('scope')
        fig.text(.046,.79,plan.get('design_label','研究方法' if zh else 'Study design'),fontsize=10,fontweight='bold',color=GREEN)
        fig.text(.046,.72,wrapped(design,28),va='top',fontsize=9,linespacing=1.45)
        fig.text(.046,.105,wrapped(caveat,115),fontsize=8,color='#41605d',va='top')
    fig.text(.046,.939,wrapped(plan['title'],91),size=14,weight='bold',va='top')
    if plan.get('title_ref'):book.cite(plan['title_ref'],'title')
    if mode=='pairs':
        if data['levels'][0]==data['levels'][1]:raise ValueError('Paired levels must differ.')
        left,right=map(str,data['levels']);obs=defaultdict(dict);omitted=[];outside=[]
        for n,r,sh in rows:
            key=r[data['subject']];subj='' if key is None else str(key).strip();level=str(r[data['x']]).strip()
            if level not in (left,right):outside.append(n);continue
            if not subj or subj in missing:raise ValueError('A comparison row has no subject identifier.')
            if level in obs[subj]:raise ValueError(f'Duplicate subject and level for {subj} / {level}; check the independent unit.')
            obs[subj][level]=(num(r[data['y']],missing),n,r,sh)
        pairs=[]
        for subject,values in obs.items():
            if not all(k in values and values[k][0] is not None for k in (left,right)):
                omitted.append({'subject':subject,'rows':[z[1] for z in values.values()]});continue
            a,b=values[left],values[right];pairs.append((subject,a,b,b[0]-a[0]))
        if not pairs:raise ValueError('No complete within-subject comparisons.')
        deltas=[q[3] for q in pairs];med=quantile(deltas,.5);q1=quantile(deltas,.25);q3=quantile(deltas,.75)
        metrics={'compared_levels':[left,right],'complete_pairs':len(pairs),'missing_pairs':omitted,'rows_other_levels':outside,
                 'contrast':'second minus first','median':str(med),'q25':str(q1),'q75':str(q3),'unit':unit,
                 'paired_values':[{'id':q[0],'left':str(q[1][0]),'right':str(q[2][0]),'difference':str(q[3]),'rows':[q[1][1],q[2][1]]} for q in pairs]}
        pos=[.38,.23,.32,.46] if is_abstract else [.12,.24,.46,.52]
        ax=fig.add_axes(pos,facecolor='none');axes(ax);ax.set_xlim(-.18,1.18);ax.set_xticks([0,1],data.get('level_labels',[left,right]));ax.set_ylabel(data['y_label'],size=8.5)
        for j,(subject,a,b,dd) in enumerate(pairs,1):
            gid='pair-'+str(j)
            ax.plot([0,1],[float(a[0]),float(b[0])],color='#a2bcb8',alpha=.68,lw=1.1,zorder=2)[0].set_gid(gid)
            for k,item in enumerate((a,b)):
                point=gid+'-'+str(k+1);ax.scatter(k,float(item[0]),s=15,color=(BLUE if k==0 else ORANGE),zorder=3).set_gid(point)
                source(item[1],item[2],item[3],point);source(item[1],item[2],item[3],gid)
        for j,k in enumerate((1,2)):
            y=quantile([row[k][0] for row in pairs],.5);ax.plot([j-.095,j+.095],[float(y)]*2,c=DARK,lw=2.1,zorder=4)
        ax2=fig.add_axes([.77,.23,.185,.46] if is_abstract else [.7,.24,.24,.52],facecolor='none');axes(ax2)
        for j,(_,a,b,d) in enumerate(sorted(pairs,key=lambda r:(r[3],r[0])),1):
            gid='change-'+str(j);ax2.scatter(((j%5)-2)*.037,float(d),s=18,alpha=.82,edgecolor='white',linewidth=.3,color=ORANGE).set_gid(gid)
            source(a[1],a[2],a[3],gid);source(b[1],b[2],b[3],gid)
        ax2.plot([-.17,.17],[float(med)]*2,lw=2.5,c=DARK);ax2.set_xlim(-.3,.3);ax2.set_xticks([]);ax2.yaxis.set_major_locator(MaxNLocator(nbins=5))
        ax2.set_title(data.get('change_label','Paired change')+' ('+unit+')',size=8.7,pad=6);ax2.grid(axis='y')
        if is_abstract:
            fig.text(.046,.405,plan.get('effect_label','配对变化中位数' if zh else 'Median paired change'),color=GREEN,size=9,fontweight='bold')
            fig.text(.046,.315,('+' if med>0 else '')+fmt(med)+' '+unit,size=20,fontweight='bold',color=DARK)
            fig.text(.046,.251,plan.get('n_label','完整配对数' if zh else 'Complete pairs')+f'  {len(pairs)}',size=8.5)
            bounds=[fmt(z.quantize(Decimal('0.01'),rounding=ROUND_HALF_UP)) for z in (q1,q3)]
            interval=('四分位区间  '+' 至 '.join(bounds)) if zh else ('IQR  '+' to '.join(bounds))
            fig.text(.046,.192,interval+' '+unit,size=8,color='#41605d')
            fig.text(.386,.143,plan.get('mark_key','横线为中位数，每个差值点代表一对观测。' if zh else 'Bars show medians. Each change dot is one pair.'),size=7,color='#41605d')
        else:fig.text(.125,.12,f'n = {len(pairs)}   ·   '+data.get('change_label','Paired change')+' '+fmt(med)+' '+unit,size=9)
    elif mode=='heat':
        ax=fig.add_axes([.15,.26,.65,.49] if not is_abstract else [.43,.24,.38,.48]);cols=data['columns'];ys=data['levels'];grid={};notes=[]
        for n,r,sh in rows:
            k=(str(r[data['x']]),str(r[data['y']]))
            if k not in {(str(x),str(y)) for x in cols for y in ys}:raise ValueError('A cell key is outside the requested matrix.')
            if k in grid:raise ValueError('Resolve duplicate heatmap cells before plotting.')
            grid[k]=(num(r[data['value']],missing),n,r,sh)
        from matplotlib.patches import Rectangle
        vals=[float(v[0]) for v in grid.values() if v[0] is not None]
        if not vals:raise ValueError('No finite cell values.')
        limit=max(abs(x) for x in vals) or 1
        cm=colors.LinearSegmentedColormap.from_list('contrast',[ORANGE,'#faf7ec',BLUE])
        norm=colors.Normalize(-limit,limit) if min(vals)<0 else colors.Normalize(min(vals),max(vals) if max(vals)>min(vals) else min(vals)+1)
        if min(vals)>=0:cm=colors.LinearSegmentedColormap.from_list('positive',['#fbf9ea',BLUE])
        for iy,y in enumerate(ys):
            for ix,x in enumerate(cols):
                obj=grid.get((str(x),str(y)));v=obj[0] if obj else None;gid=f'cell-{iy+1}-{ix+1}'
                shade=cm(norm(float(v))) if v is not None else colors.to_rgba('#e4e6e2')
                lightness=sum(a*b for a,b in zip((.2126,.7152,.0722),[(a/12.92 if a<=.04045 else ((a+.055)/1.055)**2.4) for a in shade[:3]]))
                p=Rectangle((ix,iy),1,1,facecolor=shade,edgecolor='white',lw=.9,hatch='//' if v is None else None);p.set_gid(gid);ax.add_patch(p)
                ax.text(ix+.5,iy+.5,fmt(v) if v is not None else 'NA',ha='center',va='center',size=8.5,color='white' if lightness<.24 else DARK)
                if obj:source(obj[1],obj[2],obj[3],gid)
                notes.append({'key':[x,y],'value':str(v) if v is not None else None,'row':obj[1] if obj else None})
        ax.set_xlim(0,len(cols));ax.set_ylim(len(ys),0);ax.set_xticks([j+.5 for j in range(len(cols))],cols);ax.set_yticks([j+.5 for j in range(len(ys))],ys)
        ax.tick_params(length=0,labelsize=8);ax.spines[:].set_visible(False)
        ca=fig.add_axes([.85,.29,.018,.39]);fig.colorbar(plt.cm.ScalarMappable(norm=norm,cmap=cm),cax=ca,label=unit)
        metrics={'cells':notes,'unit':unit,'limits':[norm.vmin,norm.vmax]}
    elif mode in ('series','scatter','interval'):
        ax=fig.add_axes([.13,.23,.78,.53] if not is_abstract else [.42,.24,.52,.48],facecolor='none');axes(ax);ax.set_xlabel(data['x_label']);ax.set_ylabel(data['y_label'])
        group=defaultdict(list);omitted=[]
        for n,r,sh in rows:
            xx=num(r[data['x']],missing);yy=num(r[data['y']],missing);itemgid=f'row-{n}'
            key=str(r[data['subject']]) if data.get('subject') else ''
            if xx is None or yy is None:
                omitted.append(n);group[key].append((xx,None));continue
            dots=ax.scatter(float(xx),float(yy),s=19,color=BLUE,zorder=3,alpha=.8,edgecolor='white',linewidth=.35)
            dots.set_gid(itemgid);source(n,r,sh,itemgid);group[key].append((xx,yy))
            if mode=='interval':
                lo=num(r[data['lo']],missing);hi=num(r[data['hi']],missing)
                if lo is None or hi is None or not lo<=yy<=hi:raise ValueError('Supplied bounds do not bracket the estimate.')
                ax.vlines(float(xx),float(lo),float(hi),color=ORANGE,lw=1.5).set_gid('bounds-'+str(n));source(n,r,sh,'bounds-'+str(n))
        if mode=='series':
            for key,points in group.items():
                if any(v[0] is None for v in points):raise ValueError('Series cannot order a record lacking an x-coordinate.')
                x=sorted(points,key=lambda v:v[0])
                if len({z[0] for z in x})!=len(x):raise ValueError('Repeated x within a series requires an explicit grouping or aggregation.')
                trace='trajectory-'+str(list(group).index(key)+1)
                ax.plot([float(j) for j,k in x],[float(k) if k is not None else float('nan') for j,k in x],color='#89aaa6',lw=1.1,zorder=1)[0].set_gid(trace)
                for n,r,sh in rows:
                    if (str(r[data['subject']]) if data.get('subject') else '')==key:source(n,r,sh,trace)
        if not markmap:raise ValueError('No observed coordinates.')
        if 'x_ticks' in data:ax.set_xticks(data['x_ticks'])
        metrics={'source_rows':len(rows),'missing_rows':omitted,'unit':unit,'interval_definition':data.get('interval_type')}
        if mode=='interval' and not data.get('interval_type'):raise ValueError('Supply the definition of the original uncertainty bounds.')
    else:raise ValueError('Choose pairs, series, scatter, interval or heat from the original design.')
    if is_abstract and mode!='pairs' and plan.get('finding'):
        finding=claim('finding');fig.text(.046,.395,wrapped(finding,27),fontsize=11,color=DARK,weight='bold',va='top')
    if not is_abstract and plan.get('caption'):fig.text(.046,.075,wrapped(claim('caption'),125),size=8,color='#405d59')
    dest=out/'artwork.svg';fig.savefig(dest,format='svg',facecolor=fig.get_facecolor(),metadata={'Date':None});plt.close(fig)
    write(out/'derived.json',metrics);write(out/'mark-map.json',markmap);return dest
