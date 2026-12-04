"""Make editable, reproducible plots and compact graphical abstracts from original rows."""
from collections import defaultdict
from decimal import Decimal,InvalidOperation
from statistics import mean
import math,textwrap
from sources import write
from render import fonts

def label_font(chinese):
    if not chinese:
        return 'DejaVu Sans',None
    return fonts()

MISSING={'','na','n/a','nan','null','none','—','–','..'}
COLORS=['#23697f','#a2512d','#447454','#66549b','#875064','#576973']
MARKERS=['o','s','D','^','v','P']

def value(text):
    token=str(text if text is not None else '').strip().replace('−','-')
    if token.casefold() in MISSING:return None
    try:x=Decimal(token)
    except InvalidOperation as ex:raise ValueError(f'Original reading is not numeric: {text!r}') from ex
    if not x.is_finite():raise ValueError('A supplied reading is not finite.')
    return x

def evidence(plan,ledger):
    cfg=plan['data'];file=cfg['file'];sheet=cfg.get('sheet');head=cfg.get('header',1)
    cols,rows=ledger.rows(file,sheet,head)
    kind=cfg['kind']
    if kind in ('paired',):
        needed=['pair','condition','y']
    else:needed=['x','y']+[k for k in ('series','error') if cfg.get(k)]
    if any(cfg.get(name) not in cols for name in needed):raise ValueError('Select the named original observation columns.')
    if cfg.get('error') and (kind=='paired' or not cfg.get('error_meaning')):
        raise ValueError('Describe the supplied uncertainty and use it on a non-paired plot.')
    observations=[]
    for i,r in rows:
        item={'row':i}
        if kind=='paired':item.update(id=str(r[cfg['pair']]).strip(),condition=str(r[cfg['condition']]).strip())
        else:
            axis=r[cfg['x']]
            item.update(x=value(axis) if cfg.get('numeric_x',kind!='bar') else str(axis).strip() if axis is not None and str(axis).strip() else None)
            if cfg.get('series'):item['group']=str(r[cfg['series']])
            if cfg.get('error'):
                item['error']=value(r[cfg['error']])
                if item['error'] is not None and item['error']<0:raise ValueError(f'Negative error width on original row {i}.')
        item['y']=value(r[cfg['y']])
        item['raw_measured']=r[cfg['y']]
        for f in needed:ledger.cell(file,i,cfg[f],f'row:{i}:{f}',r[cfg[f]],sheet,head)
        observations.append(item)
    if not observations:raise ValueError('There are no original measurements.')
    return cfg,observations

def paired(ax,cfg,obs,cn):
    a,b=cfg['levels']
    if a==b:raise ValueError('Choose two different original conditions.')
    original=defaultdict(dict);excluded=[];levels=set()
    for point in obs:
        key,tag=point['id'],point['condition']
        if tag not in (a,b):excluded.append(point['row']);continue
        if not key or key=='None':raise ValueError('A selected observation needs its paired identity.')
        if tag in original[key]:raise ValueError(f'Repeated measurement for {key} and {tag}; specify a unique paired identity.')
        original[key][tag]=point;levels.add(tag)
    if len(levels)!=2:raise ValueError('Both named conditions must occur.')
    rows=[];differences=[]
    for i,(key,values) in enumerate(original.items()):
        left,right=values.get(a),values.get(b)
        diff=right['y']-left['y'] if left and right and left['y'] is not None and right['y'] is not None else None
        if diff is not None:
            differences.append(diff);amount=float(diff)
            ax.barh(i,amount,height=.57,color=COLORS[0] if amount>=0 else COLORS[1],edgecolor='black',linewidth=.4)
            if not amount:ax.scatter([0],[i],s=20,color=COLORS[0],zorder=3)
        else:ax.text(.98,i,'缺配' if cn else 'incomplete',transform=ax.get_yaxis_transform(),ha='right',va='center',color='#405562')
        rows.append({'id':key,'base':left,'comparison':right,'difference':diff})
    if not differences:raise ValueError('No original pair has both measurements.')
    ax.set_yticks(range(len(original)),['\n'.join(textwrap.wrap(x,width=19)) for x in original]);ax.invert_yaxis()
    ax.axvline(0,color='#37434a',linewidth=1)
    ax.set_xlabel(f'{b} - {a}'+(' ('+cfg['unit']+')' if cfg.get('unit') else ''))
    return {'levels':[a,b],'pairs':rows,'mean_difference':mean(differences),'complete':len(differences),'incomplete':len(rows)-len(differences),'excluded_rows':excluded}

def plot(ax,cfg,points):
    chart=cfg['kind']
    if chart not in ('line','scatter','bar'):raise ValueError('Choose a line, scatter, bar or paired chart.')
    numeric=cfg.get('numeric_x',chart!='bar')
    categories=[]
    groups=defaultdict(list)
    for x in points:
        pos=x['x']
        if pos is None:continue
        if not numeric and pos not in categories:categories.append(pos)
        groups[x.get('group','')].append(x)
    if not any(p['y'] is not None and p['x'] is not None for p in points):raise ValueError('No valid x-y observation is available.')
    if numeric and chart=='bar':
        xs=sorted({float(p['x']) for g in groups.values() for p in g})
        spacing=min((b-a for a,b in zip(xs,xs[1:])),default=1)
    else:spacing=1
    for i,(name,obs) in enumerate(groups.items()):
        color=COLORS[i%len(COLORS)];xs=[float(p['x']) if numeric else categories.index(p['x']) for p in obs]
        ys=[float(p['y']) if p['y'] is not None else math.nan for p in obs]
        if chart=='line':
            sequence=sorted(range(len(xs)),key=lambda i:xs[i])
            ax.plot([xs[k] for k in sequence],[ys[k] for k in sequence],color=color,lw=1.55,zorder=2)
        if chart=='bar':
            width=.73*spacing/len(groups);xs=[x+(i-(len(groups)-1)/2)*width for x in xs]
            positions=[(x,y) for x,y in zip(xs,ys) if not math.isnan(y)]
            if positions:ax.bar(*zip(*positions),width=width,color=color,edgecolor='black',linewidth=.45,label=name)
        else:
            ax.scatter(xs,ys,c=color,marker=MARKERS[i%len(MARKERS)],s=23,label=name,edgecolors='black',linewidths=.31,zorder=3,alpha=.83)
        for x,p in zip(xs,obs):
            if p.get('error') is not None and p['y'] is not None:
                ax.errorbar(x,float(p['y']),yerr=float(p['error']),fmt='none',ecolor=color,elinewidth=.95,capsize=2.5,zorder=3)
    if not numeric:
        width=max(7,min(24,92//max(1,len(categories))))
        labels=['\n'.join(textwrap.wrap(s,width=width)) for s in categories]
        ax.set_xticks(range(len(labels)),labels)
        if len(labels)>8:
            for tick in ax.get_xticklabels():tick.set_rotation(25);tick.set_horizontalalignment('right')
    if cfg.get('ylim'):
        limits=cfg['ylim']
        if len(limits)!=2 or limits[0]>=limits[1]:raise ValueError('The y-axis bounds must be increasing.')
        if chart=='bar' and not limits[0]<=0<=limits[1]:raise ValueError('The stated bar axis needs a visible zero baseline.')
        ax.set_ylim(*limits)
    ax.set_xlabel(cfg.get('x_label',cfg['x']))
    ax.set_ylabel(cfg.get('y_label',cfg['y'])+(' ('+cfg['unit']+')' if cfg.get('unit') else ''))
    if len(groups)>1:
        ax.legend(title=cfg.get('series_label',cfg.get('series')),title_fontsize=8,frameon=False,
                  ncols=min(5,len(groups)),loc='lower left',bbox_to_anchor=(0,1),borderaxespad=.15,fontsize=8)
    good=[p for p in points if p['y'] is not None and p['x'] is not None]
    return {'valid':len(good),'missing':len(points)-len(good),'range':[min((p['y'] for p in good)),max((p['y'] for p in good))]}

def build(profile,plan,ledger,out):
    if plan.get('original_svg'):
        from svg_revision import revise
        return revise(plan,ledger,out)
    if profile['builder']=='abstract' and not plan.get('data'):
        from diagram import build as diagram
        return diagram(profile,plan,ledger,out)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.font_manager import fontManager
    from matplotlib.ticker import MaxNLocator
    cfg,points=evidence(plan,ledger)
    abstract=profile['builder']=='abstract';cn=plan.get('language')!='en'
    family,file=label_font(cn)
    if file:
        try:fontManager.addfont(file)
        except (RuntimeError,OSError):family='sans-serif'
    width,height=plan.get('dimensions_mm',[188,112] if abstract else [170,105])
    if min(width,height)<30:raise ValueError('Supply physical millimetre dimensions that allow a readable plot.')
    with plt.rc_context({'font.family':family,'svg.fonttype':'none','font.size':9.2,'axes.spines.top':False,'axes.spines.right':False,'axes.unicode_minus':False}):
        fig=plt.figure(figsize=(width/25.4,height/25.4),layout=None)
        axis_top=.76 if cfg.get('series') else .81
        axis=fig.add_axes([.43,.22,.50,.45 if cfg.get('series') else .47] if abstract else [.14,.22,.80,axis_top-.22])
        fig.text(.05,.91,plan['title'],color='#172b38',fontsize=13,weight='bold')
        axis.grid(axis='x' if cfg['kind']=='paired' else 'y',color='#dbe3e7',linewidth=.6)
        axis.set_axisbelow(True)
        marks=paired(axis,cfg,points,cn) if cfg['kind']=='paired' else plot(axis,cfg,points)
        if cfg['kind']!='paired':axis.yaxis.set_major_locator(MaxNLocator(nbins=5))
        if abstract:
            design=plan['design'];scope=plan['scope']
            for item in (design,scope):ledger.add(item['source'],item['label'])
            fig.text(.05,.76,design['label'],fontsize=11,weight='bold',color='#172b38')
            fig.text(.05,.71,'\n'.join(textwrap.wrap(design['text'],width=23)),fontsize=9,va='top',linespacing=1.4)
            amount=marks.get('mean_difference')
            finding=(f'{float(amount):+.4g} {cfg.get("unit","")}' if amount is not None else ' to '.join(f'{float(v):.5g}' for v in marks['range'])+' '+cfg.get('unit',''))
            if plan.get('result_text'):
                ledger.add(plan['result_source'],'plotted-result')
                finding=plan['result_text']
            result_label=('完整配对的平均差' if amount is not None else '观测值范围') if cn else ('Mean paired change' if amount is not None else 'Observed range')
            fig.text(.05,.37,plan.get('result_label',result_label),fontsize=11,weight='bold')
            fig.text(.05,.32,'\n'.join(textwrap.wrap(finding,width=24)),fontsize=10.5,color=COLORS[0],weight='bold',va='top')
            if amount is not None and not plan.get('result_text'):
                total=marks['complete']+marks['incomplete']
                coverage=f"完整配对 {marks['complete']}/{total}" if cn else f"Complete pairs {marks['complete']}/{total}"
                fig.text(.05,.245,coverage,fontsize=8.3,color='#354956')
            caption=scope['label']+' · '+scope['text']
            fig.text(.05,.063,'\n'.join(textwrap.wrap(caption,width=93)),fontsize=8.2,color='#354956')
        elif cfg.get('error_meaning'):
            fig.text(.14,.073,cfg['error_meaning'],fontsize=8,color='#354956')
        elif plan.get('note'):
            fig.text(.14,.073,plan['note'],fontsize=8,color='#354956')
        fig.savefig(out/'figure.svg',format='svg')
        plt.close(fig)
    write(out/'measurement-map.json',{'source':cfg['file'],'unit':cfg.get('unit'),'observations':points,'result':marks})
    return {'editable':'figure.svg','geometry':cfg['kind'],'observation_count':len(points),'derived_result':{k:v for k,v in marks.items() if k not in ('pairs','excluded_rows')}}
