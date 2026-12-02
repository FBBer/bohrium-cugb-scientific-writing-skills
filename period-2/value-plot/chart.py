"""Draw directly from source rows; preserve each raw token and the graphic it controls."""
import csv
import math
from collections import defaultdict
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
from matplotlib import font_manager, pyplot as plt, ticker
from casework import write
from evidence import inside,digest
COLORS=['#286682','#bc582b','#487346','#775698','#987031','#555555']
MARKERS=['o','s','D','^','v','P']
MISSING={'','na','n/a','nan','null','—','–','..'}
def number(v):
    if str(v).strip().lower() in MISSING or v is None:return None
    result=float(str(v).strip().replace('−','-'))
    if not math.isfinite(result):raise ValueError('Non-finite number: '+str(v))
    return result
def table(root,spec):
    path=inside(root,spec['file'])
    if path.suffix.lower()=='.xlsx':
        from openpyxl import load_workbook
        wb=load_workbook(path,read_only=True,data_only=True)
        try:
            sheet=wb[spec['sheet']] if spec.get('sheet') else wb.active
            items=list(sheet.values);start=int(spec.get('header_row',1))
            headers=list(items[start-1])
            return [(f'{sheet.title}!{n}',dict(zip(headers,values))) for n,values in enumerate(items[start:],start+1)]
        finally: wb.close()
    with path.open(encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f,delimiter=spec.get('delimiter','\t' if path.suffix.lower()=='.tsv' else ','))
        data=[]
        for row in reader:data.append((f'L{reader.line_num}',row))
        return data
def apply_fonts(font=None):
    preferred=[font] if font else []
    preferred+=['Noto Sans CJK SC','PingFang SC','Source Han Sans SC','Microsoft YaHei','Arial Unicode MS','DejaVu Sans']
    names={f.name for f in font_manager.fontManager.ttflist}
    selected=[f for f in preferred if f in names] or ['DejaVu Sans']
    plt.rcParams.update({'font.family':selected,'svg.fonttype':'none','pdf.fonttype':42,'axes.unicode_minus':False,
                         'font.size':9,'axes.spines.top':False,'axes.spines.right':False})
    return selected
def build(p,root,out,mode):
    spec=p['data']; rows=table(root,spec); path=inside(root,spec['file']);fields=[spec['x'],spec['y']]
    for key in ('series','error'): 
        if spec.get(key):fields.append(spec[key])
    if not rows or any(k not in rows[0][1] for k in fields):raise ValueError('Missing data or exact column name: '+repr(fields))
    if spec.get('error') and not spec.get('error_definition'):raise ValueError('Identify the uncertainty in the source before including it.')
    chart=p.get('kind','scatter')
    if chart not in ('scatter','line','bar'):raise ValueError('This row renderer supports scatter, line and grouped bar; use the case-specific plotting method for other geometries.')
    data=[];missing=[];series=defaultdict(list)
    numeric=spec.get('x_type','number')=='number'
    categories=[]
    for loc,row in rows:
        rawx=row[spec['x']];rawy=row[spec['y']];key=str(row[spec['series']]) if spec.get('series') else str(spec['y'])
        x=number(rawx) if numeric else str(rawx).strip() if rawx is not None else ''
        y=number(rawy)
        if x is None or x=='': missing.append({'location':loc,'reason':'missing x'});continue
        if not numeric and x not in categories:categories.append(x)
        error=number(row[spec['error']]) if spec.get('error') else None
        if error is not None and error<0:raise ValueError('Negative error extent at '+loc)
        rec={'id':f'mark-{len(data)+1}','file':spec['file'],'location':loc,'series':key,'x':x,'y':y,'raw_x':rawx,'raw_y':rawy,'error':error}
        data.append(rec);series[key].append(rec)
        if y is None: missing.append({'location':loc,'reason':'missing y; left as a gap'})
    if not any(r['y'] is not None for r in data):raise ValueError('No numeric observations to plot.')
    fonts=apply_fonts(p.get('font'));w=p.get('width_mm',165)/25.4;h=p.get('height_mm',98)/25.4
    fig,ax=plt.subplots(figsize=(w,h),layout='constrained')
    for j,(key,items) in enumerate(series.items()):
        color=COLORS[j%len(COLORS)];shape=MARKERS[j%len(MARKERS)]
        xs=[r['x'] if numeric else categories.index(r['x']) for r in items]
        if chart=='line':
            order=sorted(range(len(items)),key=lambda i:xs[i])
            ax.plot([xs[i] for i in order],[items[i]['y'] if items[i]['y'] is not None else float('nan') for i in order],
                    c=color,linewidth=1.6,label='_nolegend_')
        first=True
        for x,r in zip(xs,items):
            if r['y'] is None:continue
            label=key if first else '_nolegend_';first=False
            if chart=='bar':
                xx=x+(j-(len(series)-1)/2)*.75/len(series)
                mark=ax.bar(xx,r['y'],width=.75/len(series),color=color,label=label,edgecolor='black',linewidth=.5)[0]
            else:
                xx=x;mark=ax.scatter([x],[r['y']],s=28,marker=shape,c=[color],edgecolors='black',linewidths=.5,label=label,zorder=3)
            mark.set_gid(r['id'])
            if r['error'] is not None:ax.errorbar([xx],[r['y']],yerr=r['error'],fmt='none',ecolor=color,capsize=3,linewidth=1)
    if not numeric:ax.set_xticks(range(len(categories)),categories)
    ax.set_xlabel(p.get('xlabel',spec['x']));ax.set_ylabel(p.get('ylabel',spec['y']))
    ax.set_title(p['title'],loc='left',fontweight='bold',pad=9,fontsize=12)
    ax.grid(axis='y',linewidth=.45,alpha=.28);ax.set_axisbelow(True);ax.yaxis.set_major_locator(ticker.MaxNLocator(nbins=6))
    if len(series)>1:ax.legend(frameon=False,loc='upper left',bbox_to_anchor=(1.0,1),borderaxespad=0)
    if spec.get('error_definition'):fig.supxlabel(spec['error_definition'],fontsize=8)
    for ext in ['svg','pdf','png']:fig.savefig(out/f'figure.{ext}',dpi=int(p.get('dpi',300)))
    plt.close(fig)
    write(out/'data-map.json',{'source_sha256':digest(path),'fields':spec,'marks':data,'missing':missing,'fonts':fonts})
    write(out/'figure-plan.json',p)
    return {'editable':'figure.svg','objects':sum(r['y'] is not None for r in data),'series':len(series),'missing':len(missing)}
