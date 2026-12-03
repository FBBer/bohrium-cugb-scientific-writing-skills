"""Draw directly from source rows; preserve each raw token and the graphic it controls."""
import textwrap
import csv
import json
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
    if path.suffix.lower() in ('.json','.jsonl'):
        if path.suffix.lower()=='.jsonl':
            return [(f'L{n}',json.loads(line)) for n,line in enumerate(path.read_text(encoding='utf-8-sig').splitlines(),1) if line.strip()]
        obj=json.loads(path.read_text(encoding='utf-8-sig'));pointer=spec.get('pointer','')
        if pointer and not pointer.startswith('/'):raise ValueError('Use a JSON Pointer relative to the original file.')
        for part in pointer.split('/')[1:]:
            key=part.replace('~1','/').replace('~0','~');obj=obj[int(key)] if isinstance(obj,list) else obj[key]
        if not isinstance(obj,list) or not all(isinstance(v,dict) for v in obj):raise ValueError('Select a JSON array of row objects.')
        return [(pointer+'/'+str(n),v) for n,v in enumerate(obj)]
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
        for _ in range(int(spec.get('header_row',1))-1):next(f,None)
        reader=csv.DictReader(f,delimiter=spec.get('delimiter','\t' if path.suffix.lower()=='.tsv' else ','))
        data=[]
        for row in reader:data.append((f"L{reader.line_num+int(spec.get('header_row',1))-1}",row))
        return data
def apply_fonts(font=None):
    preferred=[font] if font else []
    preferred+=['Noto Sans CJK SC','PingFang SC','Source Han Sans SC','Microsoft YaHei','Arial Unicode MS','DejaVu Sans']
    names={f.name for f in font_manager.fontManager.ttflist}
    selected=[f for f in preferred if f in names] or ['DejaVu Sans']
    from fontTools.ttLib import TTFont
    def truetype_outlines(family):
        try:
            path=font_manager.findfont(family,fallback_to_default=False)
            with TTFont(path,fontNumber=0,lazy=True) as face:return 'glyf' in face
        except (ImportError,OSError,ValueError):return False
    if not font:
        # Prefer a CJK font whose outlines match the TrueType PDF embedding.
        viable=[s for s in selected if s!='DejaVu Sans' and truetype_outlines(s)]
        selected=viable+[s for s in selected if s not in viable]
    pdf_type=42 if truetype_outlines(selected[0]) else 3
    plt.rcParams.update({'font.family':selected,'svg.fonttype':'none','pdf.fonttype':pdf_type,'axes.unicode_minus':False,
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
    data=[];missing=[];uncertainty_missing=[];series=defaultdict(list)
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
        if spec.get('error') and y is not None and error is None:
            uncertainty_missing.append(loc)
        rec={'id':f'mark-{len(data)+1}','file':spec['file'],'location':loc,'series':key,'x':x,'y':y,'raw_x':rawx,'raw_y':rawy,'error':error}
        if spec.get('error'):rec['raw_error']=row[spec['error']]
        data.append(rec);series[key].append(rec)
        if y is None: missing.append({'location':loc,'reason':'missing y; left as a gap'})
    if not any(r['y'] is not None for r in data):raise ValueError('No numeric observations to plot.')
    fonts=apply_fonts(p.get('font'));w=p.get('width_mm',165)/25.4;h=p.get('height_mm',98)/25.4
    fig,ax=plt.subplots(figsize=(w,h),layout='constrained')
    unique=sorted({r['x'] for r in data}) if numeric else []
    space=min((b-a for a,b in zip(unique,unique[1:]) if b>a),default=1)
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
                xx=x+(j-(len(series)-1)/2)*.75*space/len(series)
                mark=ax.bar(xx,r['y'],width=.75*space/len(series),color=color,label=label,edgecolor='black',linewidth=.5)[0]
            else:
                xx=x;mark=ax.scatter([x],[r['y']],s=28,marker=shape,c=[color],edgecolors='black',linewidths=.5,label=label,zorder=3)
            mark.set_gid(r['id'])
            if r['error'] is not None:ax.errorbar([xx],[r['y']],yerr=r['error'],fmt='none',ecolor=color,capsize=3,linewidth=1)
    if not numeric:
        labels=categories
        if spec.get('layout_labels'):
            # Keep the original keys in data-map.json and only reflow the displayed labels.
            width=max(8,min(24,int(105*fig.get_figwidth()/6.5/max(1,len(categories)))))
            labels=[]
            for value in categories:
                parts=value.split(' · ')
                lines=[ln for part in parts for ln in (textwrap.wrap(part,width=width) or [part])]
                labels.append('\n'.join(lines))
        ax.set_xticks(range(len(categories)),labels)
        if spec.get('layout_labels') and len(labels)>1:
            fig.canvas.draw()
            positions=[t.get_window_extent(fig.canvas.get_renderer()) for t in ax.get_xticklabels()]
            if any(first.x1+2>second.x0 for first,second in zip(positions,positions[1:])):
                for tick in ax.get_xticklabels():tick.set_rotation(30);tick.set_horizontalalignment('right');tick.set_rotation_mode('anchor')
    ax.set_xlabel(p.get('xlabel',spec['x']));ax.set_ylabel(p.get('ylabel',spec['y']))
    ax.set_title(p['title'],loc='left',fontweight='bold',pad=9,fontsize=12)
    ax.grid(axis='y',linewidth=.45,alpha=.28);ax.set_axisbelow(True);ax.yaxis.set_major_locator(ticker.MaxNLocator(nbins=6))
    for axis in ('x','y'):
        limit=p.get(axis+'lim')
        if limit is not None:
            if len(limit)!=2 or not limit[0]<limit[1]:raise ValueError('Provide increasing axis limits')
            if chart=='bar' and axis=='y' and not(limit[0]<=0<=limit[1]) and not p.get('scale_note'):
                raise ValueError('A cropped bar axis requires an explicit scale note.')
            getattr(ax,'set_'+axis+'lim')(limit)
    if len(series)>1:ax.legend(frameon=False,loc='upper left',bbox_to_anchor=(1.0,1),borderaxespad=0)
    if spec.get('error_definition'):
        note=spec['error_definition']
        if uncertainty_missing and spec.get('layout_labels'):
            zh=any('\u3400'<=c<='\u9fff' for c in note)
            note+=f'。{len(uncertainty_missing)} 个有效观测缺不确定度' if zh else f' · Extent unavailable for {len(uncertainty_missing)} observed point(s).'
        fig.supxlabel('\n'.join(textwrap.wrap(note,width=100)),fontsize=8,color='#263d4b')
    for ext in ['svg','pdf','png']:fig.savefig(out/f'figure.{ext}',dpi=int(p.get('dpi',300)))
    plt.close(fig)
    write(out/'data-map.json',{'source_sha256':digest(path),'fields':spec,'marks':data,'missing':missing,'fonts':fonts,'uncertainty_missing':uncertainty_missing})
    write(out/'figure-plan.json',p)
    return {'editable':'figure.svg','objects':sum(r['y'] is not None for r in data),'series':len(series),'missing':len(missing)}
