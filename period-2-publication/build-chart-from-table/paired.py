"""Plot matched observations and their within-unit differences from the original table."""
from collections import OrderedDict
from statistics import mean
from pathlib import Path
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D
from casework import write
from chart import apply_fonts, number, table
from evidence import inside, digest

def build(p, root, out, mode):
    spec=p['data']; levels=[str(k) for k in spec['levels']]
    if len(levels)!=2 or len(set(levels))!=2:
        raise ValueError('Specify two distinct condition values in subtraction order.')
    groups=OrderedDict(); unused=[]
    for loc,row in table(root,spec):
        pair=row[spec['pair']]; raw=row[spec['y']]; level=str(row[spec['condition']])
        if pair is None or not str(pair).strip() or level not in levels:
            unused.append({'location':loc,'reason':'missing pair ID or condition outside selected contrast'});continue
        cells=groups.setdefault(str(pair),{})
        if level in cells:raise ValueError(f'Duplicate measurement for pair {pair}, condition {level}. Resolve actual replicates before plotting.')
        cells[level]={'location':loc,'raw':raw,'value':number(raw)}
    if not groups or not any(c['value'] is not None for cells in groups.values() for c in cells.values()):
        raise ValueError('No selected numeric observations.')
    apply_fonts(p.get('font')); zh=any('\u3400'<=c<='\u9fff' for c in p['title'])
    ttl=p.get('panel_titles',['配对观测','逐对差值'] if zh else ['Matched observations','Within-pair differences'])
    fig,(left,right)=plt.subplots(1,2,figsize=(p.get('width_mm',182)/25.4,p.get('height_mm',104)/25.4),layout='constrained',gridspec_kw={'width_ratios':[1,1.15]})
    fig.suptitle(p['title'],x=.012,ha='left',fontweight='bold',fontsize=13)
    for ax,title in zip((left,right),ttl):
        ax.set_title(title,loc='left',fontsize=10,pad=8);ax.set_axisbelow(True)
    right.grid(axis='x',lw=.5,alpha=.32)
    right.axvline(0,color='#47595c',lw=.8,ls='--'); colors=['#216988','#b54c23']
    all_records=[]; diffs=[]; ypos=[]; names=[]; ends=[]
    for i,(key,cells) in enumerate(groups.items()):
        values=[cells.get(l,{}).get('value') for l in levels]
        delta=values[1]-values[0] if all(x is not None for x in values) else None
        if delta is not None:
            left.plot([0,1],values,color='#89999e',lw=1.05,zorder=1)
            m=right.scatter(delta,i,s=27,zorder=3,color='#176878',edgecolor='black',linewidth=.4);m.set_gid(f'paired-difference-{i+1}')
            diffs.append(delta)
        for k,val in enumerate(values):
            if val is not None:
                m=left.scatter(k,val,color=colors[k],s=29,edgecolor='black',marker=['o','s'][k],linewidth=.45,zorder=3);m.set_gid(f'pair-{i+1}-level-{k+1}')
        shown=str(p.get('pair_names',{}).get(key,key))
        if values[1] is not None:ends.append((values[1],shown))
        ypos.append(i); names.append(shown if delta is not None else shown+('（缺配）' if zh else ' (unpaired)'))
        all_records.append({'pair':key,'cells':cells,'difference':delta,'sign':f'{levels[1]} minus {levels[0]}'})
    if p.get('label_differences') and len(groups)<=12 and diffs:
        precision=int(p.get('difference_decimals',2))
        if not 0<=precision<=10:raise ValueError('Choose a displayed precision between 0 and 10.')
        center=(min([0]+diffs)+max([0]+diffs))/2
        for idx,row in enumerate(all_records):
            value=row['difference']
            if value is None:continue
            rightward=value<center
            tag=right.annotate(f'{value:.{precision}f}',xy=(value,idx),xytext=(6 if rightward else -6,0),
                               textcoords='offset points',ha='left' if rightward else 'right',va='center',fontsize=8,color='#233b40')
            tag.set_gid(f'difference-value-{idx+1}')
    if diffs:
        name=('均值' if zh else 'Mean')+f' (n={len(diffs)})';y=len(names)+.3
        right.axhline(len(names)-.45,color='#9da6a8',lw=.6)
        m=right.scatter(mean(diffs),y,marker='D',s=42,color='#a84622',edgecolor='black',linewidth=.5);m.set_gid('mean-paired-difference')
        ypos.append(y);names.append(name)
        value=mean(diffs);decimals=int(p.get('difference_decimals',2))
        if not 0<=decimals<=10:raise ValueError('difference_decimals must be between 0 and 10.')
        label=f'{value:.{decimals}f}'+(' '+spec['unit'] if spec.get('unit') else '')
        low,high=right.get_xlim();anchor='right' if value>(low+high)/2 else 'left'
        note=right.annotate(label,xy=(value,y),xytext=(-8 if anchor=='right' else 8,-7),textcoords='offset points',
                            ha=anchor,va='bottom',fontsize=8,color='#542A14')
        note.set_gid('mean-paired-label')
    right.set_yticks(ypos,names);right.invert_yaxis()
    if 0<len(ends)<=12 and p.get('direct_labels',True):
        lo,hi=left.get_ylim();gap=(hi-lo)*.06
        points=sorted(ends);levels_y=[]
        for value,tag in points:levels_y.append(max(value,levels_y[-1]+gap) if levels_y else value)
        if levels_y[-1]>hi:levels_y=[y-(levels_y[-1]-hi) for y in levels_y]
        for (value,tag),y in zip(points,levels_y):
            left.annotate(tag,xy=(1,value),xytext=(1.16,y),fontsize=7,va='center',ha='left',
                          arrowprops={'arrowstyle':'-','color':'#52646b','lw':.55},annotation_clip=False)
    if p.get('pair_label'):right.set_ylabel(p['pair_label'])
    left.set_xlim(-.17,1.51 if len(ends)<=12 else 1.18);left.set_xticks([0,1],p.get('level_labels',levels))
    lo,hi=left.get_ylim();xmin,xmax=left.get_xlim()
    stop=(1.025-xmin)/(xmax-xmin)
    for tick in left.get_yticks():
        if lo<tick<hi:left.axhline(tick,xmin=0,xmax=stop,color='#bcc7c9',lw=.5,alpha=.55,zorder=0)
    left.set_ylim(lo,hi)
    left.set_ylabel(p.get('ylabel',spec['y']))
    right.set_xlabel(p.get('difference_label',levels[1]+' − '+levels[0]))
    note=p.get('caption')
    if note:fig.supxlabel(note,fontsize=8)
    for ext in ('svg','pdf','png'):fig.savefig(out/('figure.'+ext),dpi=p.get('dpi',300))
    plt.close(fig)
    write(out/'data-map.json',{'source':spec['file'],'source_sha256':digest(inside(root,spec['file'])),'fields':spec,'pairs':all_records,'excluded':unused,'complete':len(diffs),'mean_difference':mean(diffs) if diffs else None})
    write(out/'figure-plan.json',p)
    return {'editable':'figure.svg','pairs_total':len(groups),'pairs_complete':len(diffs),'mean_difference':mean(diffs) if diffs else None}
