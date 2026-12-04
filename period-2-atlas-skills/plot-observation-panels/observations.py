"""Editable scientific panels and graphical abstracts, drawn from the actual supplied observations."""
import math,statistics,textwrap
from collections import defaultdict
from decimal import Decimal,InvalidOperation
import re
from materials import write_json
from preview import font_info

COLORS=['#267b82','#bc683d','#5e72a5','#648352','#90617e','#9a8743']
SYMBOLS=['o','s','^','D','v','P']
EMPTY={'','na','n/a','nan','null','none','—','..','–'}


def number(token):
    s='' if token is None else str(token).strip().replace('−','-')
    if s.lower() in EMPTY:return None
    try:d=Decimal(s)
    except InvalidOperation as err:raise ValueError(f'Expected an original numeric reading, got {token!r}.') from err
    if not d.is_finite():raise ValueError('An input numeric value must be finite.')
    return d


def rows_from(spec,book,fields):
    if 'observations' in spec:
        rows=[]
        for i,r in enumerate(spec['observations'],1):
            refs=r.get('refs') or [r['ref']]
            for ref in refs:book.evidence(ref,f'measurement/{i}')
            rows.append((i,{key:r['values'][key] for key in fields}))
        return rows
    return book.observations(spec,fields,'mark')


def configure():
    import matplotlib as mpl
    mpl.use('Agg')
    import matplotlib.pyplot as plt
    return plt


def readable_units(path):
    from lxml import etree as xml
    ns='http://www.w3.org/2000/svg'
    svg=xml.parse(str(path),xml.XMLParser(resolve_entities=False,no_network=True))
    changed=False
    for label in svg.xpath('//*[local-name()="text" or local-name()="tspan"]'):
        value=label.text
        if not value or len(label) or not re.search('[°µμ±−≤≥×]',value):continue
        parts=re.split(r'([°µμ±−≤≥×]+(?:[A-Za-z0-9]+)?)',value)
        label.text=parts[0]
        for i in range(1,len(parts),2):
            span=xml.SubElement(label,'{'+ns+'}tspan')
            span.set('style',"font-family:'DejaVu Sans',Arial,sans-serif")
            span.text=parts[i];span.tail=parts[i+1]
        changed=True
    if changed:svg.write(str(path),encoding='UTF-8',xml_declaration=True)


def base_axes(ax):
    ax.spines['top'].set_visible(False);ax.spines['right'].set_visible(False)
    ax.spines['bottom'].set_color('#52646d');ax.spines['left'].set_color('#52646d')
    ax.tick_params(color='#536670',labelcolor='#30434a',width=.7)
    ax.set_axisbelow(True)
    ax.grid(axis='y',color='#dce5e7',lw=.6)


def shortlines(text,limit):
    import unicodedata
    lines=[];row='';wide=0
    for word in textwrap.TextWrapper(width=10000).wordsep_re.split(str(text)):
        if not word:continue
        units=sum(2 if unicodedata.east_asian_width(ch) in 'WF' else 1 for ch in word)
        if row and wide+units>limit:lines.append(row.rstrip());row='';wide=0
        if units>limit:
            for ch in word:
                inc=2 if unicodedata.east_asian_width(ch) in 'WF' else 1
                if wide+inc>limit and row:lines.append(row.rstrip());row='';wide=0
                row+=ch;wide+=inc
        elif word.strip() or row:row+=word;wide+=units
    if row.strip():lines.append(row.rstrip())
    return '\n'.join(lines)


def prepare(spec,book):
    x,y=spec['x'],spec['y']
    group=spec.get('group')
    keys=list(dict.fromkeys(k for k in (x,y,group,spec.get('error'),spec.get('value')) if k))
    data=[]
    for row,original in rows_from(spec,book,keys):
        d={'row':row,'raw':original}
        if spec['kind']=='heatmap':
            d.update(x=original[x],y=original[y],value=number(original[spec['value']]))
        else:
            d['x']=number(original[x]) if spec.get('numerical_x',spec['kind'] in ('scatter','line')) else (None if str(original[x]).strip().casefold() in EMPTY else original[x])
            d['y']=number(original[y]);d['group']=str(original[group]) if group else ''
            if spec.get('error'):
                v=number(original[spec['error']])
                if not spec.get('error_definition') or (v is not None and v<0):raise ValueError('Error bars need a nonnegative original width and its stated definition.')
                d['error']=v
        data.append(d)
    return data


def heatmap(ax,fig,spec,data,cn):
    import numpy as np
    xs=list(dict.fromkeys(r['x'] for r in data));ys=list(dict.fromkeys(r['y'] for r in data))
    if not xs or not ys:raise ValueError('The heatmap needs labelled rows and columns.')
    vals=np.full((len(ys),len(xs)),np.nan)
    present=set();missing=[]
    for r in data:
        key=(r['y'],r['x'])
        if key in present:raise ValueError('Specify how repeated heatmap cells should be combined.')
        present.add(key)
        if r['value'] is None:missing.append(r['row'])
        else:vals[ys.index(r['y']),xs.index(r['x'])]=float(r['value'])
    if np.isnan(vals).all():raise ValueError('The supplied heatmap has no numeric cells.')
    import matplotlib as mpl
    norm=None
    if np.nanmin(vals)<0<np.nanmax(vals):
        peak=max(abs(np.nanmin(vals)),abs(np.nanmax(vals)))
        cmap=mpl.colors.LinearSegmentedColormap.from_list('signed',['#a65a37','#f6f4eb','#246e7a'])
        norm=mpl.colors.TwoSlopeNorm(vmin=-peak,vcenter=0,vmax=peak)
    else:cmap=mpl.colormaps['YlGnBu'].copy()
    cmap.set_bad('#dfe2e3')
    im=ax.imshow(vals,aspect='auto',interpolation='nearest',cmap=cmap,norm=norm);im.set_gid('measurement-cells')
    for j,y in enumerate(ys):
        for i,x in enumerate(xs):
            v=vals[j,i]
            red,green,blue,_=cmap(im.norm(v)) if not np.isnan(v) else cmap.get_bad()
            luminance=.2126*red+.7152*green+.0722*blue
            label='NA' if np.isnan(v) else f'{v:g}'
            art=ax.text(i,j,label,ha='center',va='center',fontsize=8,color='white' if luminance<.48 else '#19333d')
            art.set_gid(f'cell-{j+1}-{i+1}')
    ax.set_xticks(range(len(xs)),[str(x) for x in xs]);ax.set_yticks(range(len(ys)),[str(y) for y in ys])
    fig.colorbar(im,ax=ax,pad=.025,fraction=.05,label=spec.get('value_label',spec['value']))
    ax.set_xlabel(spec.get('x_label',spec['x']));ax.set_ylabel(spec.get('y_label',spec['y']))
    return {'present_cells':int(np.isfinite(vals).sum()),'missing_rows':missing,'empty_coordinates':len(xs)*len(ys)-len(present)}


def sample_groups(ax,spec,data,cn):
    from matplotlib import cbook
    groups=defaultdict(list)
    for r in data:
        if r['x'] is None or str(r['x']).strip().casefold() in EMPTY:continue
        groups[str(r['x'])].append(r)
    selected=[str(k) for k in spec.get('groups',groups)]
    if not selected or any(k not in groups for k in selected):raise ValueError('The named groups must occur in the data.')
    stats=[]
    for i,g in enumerate(selected):
        points=[(r['row'],r['y']) for r in groups[g] if r['y'] is not None]
        if not points:raise ValueError(f'No valid original readings for {g}.')
        nums=[float(v) for _,v in points]
        box=cbook.boxplot_stats(nums,whis=1.5)[0];tint=COLORS[i%len(COLORS)]
        artists=ax.bxp([box],positions=[i],widths=.55,showfliers=False,patch_artist=True,
                       boxprops={'facecolor':tint,'alpha':.20,'edgecolor':tint},medianprops={'color':'#223c42','lw':1.5},
                       whiskerprops={'color':tint},capprops={'color':tint})
        artists['boxes'][0].set_gid(f'box-{i+1}')
        for j,(row,v) in enumerate(points):
            # Bounded deterministic offset along the category dimension; the original measured y is retained.
            dx=(((j*37)%101)/100-.5)*.38
            dot=ax.scatter(i+dx,float(v),s=12 if len(points)>25 else 22,color=tint,alpha=.60,linewidths=.25,edgecolors='#243c44')
            dot.set_gid(f'observation-{row}')
        median=statistics.median(v for _,v in points)
        stats.append({'group':g,'n':len(points),'missing':len(groups[g])-len(points),'median':str(median),
                      'mean':str(sum(v for _,v in points)/len(points)),'q1':box['q1'],'q3':box['q3']})
    ax.set_xticks(range(len(stats)),[f'{r["group"]}\n(n={r["n"]})' for r in stats])
    ax.set_xlim(-.6,len(stats)-.4);ax.set_ylabel(spec.get('y_label',spec['y']))
    return {'groups':stats,'selected_rows':sum(r['n'] for r in stats),'missing_rows':[r['row'] for r in data if str(r['x']) in selected and r['y'] is None],
            'outside_selected_groups':[r['row'] for r in data if str(r['x']) not in selected]}


def series(ax,spec,data,marginal=None):
    kind=spec['kind'];base_axes(ax)
    valid=[r for r in data if r['x'] is not None and r['y'] is not None]
    if not valid:raise ValueError('No complete x-y observations.')
    groups=list(dict.fromkeys(r['group'] for r in data))
    cats=list(dict.fromkeys(r['x'] for r in data if r['x'] is not None))
    numeric=spec.get('numerical_x',kind in ('line','scatter'))
    if numeric:cats=sorted(cats)
    spacing=min((float(b-a) for a,b in zip(cats,cats[1:])),default=1) if numeric else 1
    if kind=='bar':ax.axhline(0,color='#334c55',lw=.7)
    for i,g in enumerate(groups):
        color=COLORS[i%len(COLORS)];rgroup=[r for r in data if r['group']==g and r['x'] is not None]
        if kind=='line':rgroup.sort(key=lambda r:r['x'] if numeric else cats.index(r['x']))
        xx=[float(r['x']) if numeric else cats.index(r['x']) for r in rgroup]
        yy=[float(r['y']) if r['y'] is not None else math.nan for r in rgroup]
        if kind=='line':ax.plot(xx,yy,color=color,lw=1.3,zorder=1)
        first=True
        for r,x,y in zip(rgroup,xx,yy):
            if math.isnan(y):continue
            label=g if first and g else None;first=False
            if kind=='bar':
                w=.76*spacing/len(groups);xxi=x+(i-(len(groups)-1)/2)*w
                art=ax.bar(xxi,y,width=w,color=color,edgecolor='#243d45',lw=.4,label=label)[0]
            else:
                xxi=x;art=ax.scatter(xxi,y,marker=SYMBOLS[i%len(SYMBOLS)],s=18,color=color,alpha=.74,
                                      edgecolors='#1a3d45',linewidths=.24,label=label,zorder=2)
            art.set_gid('mark-'+str(r['row']))
            if r.get('error') is not None:ax.errorbar(xxi,y,yerr=float(r['error']),color='#213b44',capsize=2.5,fmt='none',lw=.8,zorder=3)
    if not numeric:ax.set_xticks(range(len(cats)),[shortlines(str(x),15) for x in cats])
    ax.set_xlabel(spec.get('x_label',spec['x']));ax.set_ylabel(spec.get('y_label',spec['y']))
    if len(groups)>1:ax.legend(loc='best',fontsize=8,ncols=min(len(groups),3),frameon=False)
    if spec.get('ylim'):
        a,b=spec['ylim']
        if a>=b or (kind=='bar' and not a<=0<=b):raise ValueError('Check requested vertical bounds and the bar baseline.')
        ax.set_ylim(a,b)
    if marginal is not None:
        if not numeric:raise ValueError('A marginal histogram requires a numeric horizontal variable.')
        marginal.hist([float(r['x']) for r in valid],bins=spec.get('bins',15),color='#91bfbe',edgecolor='white',linewidth=.6)
        marginal.set_xlim(ax.get_xlim());marginal.axis('off')
    return {'complete':len(valid),'missing_rows':[r['row'] for r in data if r['x'] is None or r['y'] is None],
            'x_min':min((r['x'] for r in valid)),'x_max':max((r['x'] for r in valid)),
            'y_min':min((r['y'] for r in valid)),'y_max':max((r['y'] for r in valid))}


def make(topic,plan,book,out):
    import matplotlib
    from matplotlib.font_manager import fontManager
    plt=configure();cn=plan.get('language','zh')!='en'
    family,font=font_info(cn)
    if font:
        try:fontManager.addfont(str(font))
        except (RuntimeError,OSError):pass
    spec=plan['measurements'];kind=spec['kind'];data=prepare(spec,book)
    abstract=topic==5
    size=plan.get('size_mm',[190,112] if abstract else [172,110])
    if len(size)!=2 or min(size)<30:raise ValueError('Provide legible positive physical dimensions in mm.')
    with matplotlib.rc_context({'font.family':family,'font.size':9,'svg.fonttype':'none','svg.hashsalt':'evidence-plate','axes.unicode_minus':False}):
        fig=plt.figure(figsize=(size[0]/25.4,size[1]/25.4),facecolor='white')
        title=shortlines(plan['title'],62 if abstract else 66)
        fig.text(.055,.945,title,va='top',fontsize=14,fontweight='bold',color='#17373e')
        gap=.036 if '\n' in title else 0
        top=.79-gap
        box=[.43,.235,.52,top-.235] if abstract else [.14,.22,.79,top-.22]
        marginal=None
        if spec.get('marginal'):
            box[3]-=.14;marginal=fig.add_axes([box[0],box[1]+box[3]+.014,box[2],.11])
        ax=fig.add_axes(box)
        if kind=='heatmap':stats=heatmap(ax,fig,spec,data,cn)
        elif kind=='distribution':
            base_axes(ax);stats=sample_groups(ax,spec,data,cn)
        elif kind in ('scatter','line','bar'):stats=series(ax,spec,data,marginal)
        else:raise ValueError('Use a distribution, heatmap, line, bar, or scatter panel.')
        if abstract:
            method=plan['study'];scope=plan['scope']
            for tag,obj in [('study',method),('scope',scope)]:book.evidence(obj['ref'],tag)
            fig.text(.055,.77-gap,method.get('label','研究设计' if cn else 'Study design'),fontsize=10.5,fontweight='bold',color='#24484c')
            fig.text(.055,.70-gap,shortlines(method['text'],27),fontsize=9,va='top',linespacing=1.35)
            if plan.get('finding'):
                finding=plan['finding'];book.evidence(finding['ref'],'finding');result=finding['text']
            elif kind=='distribution' and len(stats['groups'])==2:
                first,second=stats['groups'];diff=Decimal(second['median'])-Decimal(first['median'])
                result=f'{second["group"]} - {first["group"]}\n{float(diff):+g} {spec.get("unit","")}'
                stats['median_difference']={'base':first['group'],'comparison':second['group'],'value':str(diff),'unit':spec.get('unit','')}
            else:raise ValueError('Select a source-bound finding, or compare two observed group medians.')
            fig.text(.055,.39,plan.get('result_label','中位数之差' if cn else 'Median difference'),fontsize=10.5,fontweight='bold',color='#24484c')
            fig.text(.055,.335,shortlines(result,27),fontsize=10.5,va='top',color='#236c73',linespacing=1.3)
            caption=shortlines(scope['text'],100)
        else:
            caption=spec.get('error_definition') or plan.get('caption','')
            if isinstance(caption,dict):book.evidence(caption['ref'],'caption');caption=caption['text']
        if caption:fig.text(.055,.064,shortlines(caption,102),fontsize=8,color='#415960',va='bottom')
        fig.savefig(out/'plate.svg',format='svg',metadata={'Date':None});plt.close(fig)
    if cn:readable_units(out/'plate.svg')
    write_json(out/'observations.json',{'records':data,'computed':stats,'geometry':kind,'units':spec.get('unit')})
    return {'file':'plate.svg','pages':1,'geometry':kind,'input_row_count':len(data),'computed':stats}
