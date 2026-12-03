"""Turn a named measurement series or a typed relation list into an editable, source-located figure."""
from collections import Counter
from decimal import Decimal,InvalidOperation
from source_draft import select_table,unique_refs,require_text,infer_title,normalized

RELATIONS={
 'flow':['flow','流向','流程'], 'sequence':['sequence','precedes','先后','顺序'], 'transfer':['transfer','transport','供水','输送','物料流'],
 'feedback':['feedback','return','回流','反馈'], 'signal':['signal','measurement','测量信号','信号'],
 'activates':['activates','activation','促进','激活'], 'inhibits':['inhibits','inhibition','抑制'],
 'binds':['binds','binding','结合'], 'association':['association','associated','correlation','相关','关联'],
 'inferred':['inferred','推测','推断'], 'evidence':['evidence','supports','证据','支持']}
NAMES={'flow':'流程','sequence':'先后顺序','transfer':'输送','feedback':'反馈或回流','signal':'测量信号','activates':'促进','inhibits':'抑制','binds':'结合','association':'相关','inferred':'推断','evidence':'证据支持'}
START=('from','source','from_label','起点','来源实体','始端');END=('to','target','to_label','终点','目标实体','末端')
def relations(root,opts,mode):
    t=select_table(root,opts,lambda t:t.col(*START) and t.col(*END))
    left=t.col(*START,required=True);right=t.col(*END,required=True);kind=t.col('relation','type','relationship','关系','关系类型','线型',required=True)
    ids=[t.col('from_id','source_id','起点编号'),t.col('to_id','target_id','终点编号')]
    groups=[t.col('from_group','source_group','起点分组','起点区室'),t.col('to_group','target_group','终点分组','终点区室')]
    roles=[t.col('from_kind','source_kind','起点部件类型'),t.col('to_kind','target_kind','终点部件类型')]
    q=t.col('certainty','确定性');scope=t.col('condition','scope','限制','范围');eid=t.col('edge_id','关系编号')
    vocab={normalized(alias):typ for typ,aliases in RELATIONS.items() for alias in aliases}
    entities={};sections={};edges=[];limits=[];source_refs=[];legend={};edgeids=set()
    for n,row in t.rows:
        raw=require_text(row[kind],f'{t.name} row {n} relation');typ=vocab.get(normalized(raw))
        if not typ:raise ValueError(f'Unrecognized relationship at row {n}: {raw}. Specify its meaning in the editable plan.')
        if opts.language=='en':legend.setdefault(typ,raw)
        else:legend.setdefault(typ,NAMES[typ])
        ends=[]
        for idx,column in enumerate((left,right)):
            label=require_text(row[column],f'endpoint at row {n}');group=str(row[groups[idx]] or '').strip() if groups[idx] else ''
            ident=require_text(row[ids[idx]],'endpoint ID') if ids[idx] else label
            ref=t.ref(n,column,row[column])
            if ident in entities:
                node=entities[ident]
                if node['label']!=label or node['_group']!=group:raise ValueError(f'Endpoint {ident} has inconsistent labels/groups. Use explicit stable IDs.')
                if ref not in node['sources']:node['sources'].append(ref)
            else:
                g=sections.setdefault(group,'g'+str(len(sections)+1))
                node={'id':'n'+str(len(entities)+1),'label':label,'group':g,'_group':group,'sources':[ref]}
                if roles[idx] and row[roles[idx]]:node['kind']=str(row[roles[idx]])
                entities[ident]=node
            ends.append(node['id'])
        en=require_text(row[eid],'edge ID') if eid else 'edge-'+str(n)
        if en in edgeids:raise ValueError('Duplicate relationship ID '+en)
        edgeids.add(en);ref=t.ref(n,kind,row[kind]);source_refs.append(ref)
        e={'id':en,'from':ends[0],'to':ends[1],'type':typ,'label':raw,'sources':[t.ref(n,left,row[left]),ref,t.ref(n,right,row[right])]}
        if q and row[q] and normalized(row[q]) in ('indirect','间接'):e['certainty']='indirect'
        if scope and row[scope]:
            condition=str(row[scope]).strip();limits.append(condition);e['sources'].append(t.ref(n,scope,condition))
        edges.append(e)
    labels=Counter(node['label'] for node in entities.values())
    combinations=Counter((n['label'],n['_group']) for n in entities.values())
    for key,node in entities.items():
        group=node.pop('_group')
        if labels[node['label']]>1:node['qualifier']=group if group and combinations[(node['label'],group)]==1 else key
    group_label='Entities' if opts.language=='en' else '材料所列实体'
    sections=[{'id':value,'label':k or group_label} for k,value in sections.items()]
    title=infer_title(root,t.name.rsplit('.',1)[0])
    plan={'title':title,'groups':sections,'nodes':list(entities.values()),'edges':edges,'legend':legend,'width_mm':180,'sources':unique_refs(source_refs),
          'caption':' · '.join(dict.fromkeys(limits))}
    if mode=='apparatus' and opts.width_mm:plan['layout_fit']={'size_mm':[opts.width_mm,opts.height_mm],'margin_mm':3} if opts.height_mm else None
    inputs=[t.name]
    if mode=='apparatus' and opts.stages:
        from source_draft import Records
        log=Records(root,opts.stages);field=log.col('step','action','步骤','操作',required=True)
        plan['procedure']=[{'label':require_text(r[field],'observed step'),'sources':[log.ref(n,field,r[field])]} for n,r in log.rows]
        plan['route_title']='Recorded procedure' if opts.language=='en' else '记录所列步骤'
        inputs.append(log.name)
    return plan,inputs,['Check endpoint direction and relation legend against the original rows.']

def chart(root,opts,abstract=False):
    def suitable(t):
        return (opts.y and opts.y in t.headers or t.col('value','reading','y','测量值','读数')) and (opts.x and opts.x in t.headers or t.col('x','time','time_s','时间','横坐标') or t.col('pair','pair_id','配对编号'))
    t=select_table(root,opts,suitable)
    def field(value,aliases):
        if value:
            if value not in t.headers:raise ValueError('Original column is missing: '+value)
            return value
        return t.col(*aliases)
    y=field(opts.y,('value','reading','y','测量值','读数'));x=field(opts.x,('x','time','time_s','时间','横坐标'))
    pair=field(opts.pair,('pair','pair_id','配对编号'));condition=field(opts.condition,('condition','group','条件','组别'))
    series=field(opts.series,('series','系列'))
    if not y:raise ValueError('Specify the original measurement column with --y.')
    if opts.graph=='paired' or (pair and condition and not x and not abstract):
        if not pair or not condition or not opts.levels:raise ValueError('Paired contrast needs --pair, --condition and --levels BASE COMPARE in subtraction order.')
        present={str(row[condition]).strip() for _,row in t.rows if row[condition] is not None}
        if len(set(opts.levels))!=2 or not set(opts.levels)<=present:raise ValueError('Each requested condition must occur in the source table.')
        data={**t.data_spec(),'pair':pair,'condition':condition,'levels':opts.levels,'y':y}
        used=[pair,condition,y];kind='paired'
    else:
        if not x:raise ValueError('Specify an original horizontal coordinate or category with --x.')
        used=[x,y];kind=opts.graph or ('line' if abstract else 'scatter')
        if kind not in ('line','bar','scatter'):raise ValueError('Supported chart kinds: scatter, line, bar or paired.')
        def numeric(v):
            try:return Decimal(str(v).strip().replace('−','-')).is_finite()
            except InvalidOperation:return False
        missing={'','na','n/a','nan','null','—','–','..'}
        numeric_x=all(numeric(row[x]) for _,row in t.rows if row[x] is not None and str(row[x]).strip().casefold() not in missing)
        data={**t.data_spec(),'x':x,'y':y,'x_type':'number' if numeric_x else 'category'}
        if series:data['series']=series;used.append(series)
    ylabel=(opts.y_label or y)+(' ('+opts.unit+')' if opts.unit else '');xlabel=(opts.x_label or x or pair)+(' ('+opts.x_unit+')' if opts.x_unit else '')
    docs=unique_refs([t.header_ref(h) for h in used])
    plan={'title':infer_title(root,t.name.rsplit('.',1)[0]),'kind':kind,'data':data,'ylabel':ylabel,'xlabel':xlabel,'sources':docs}
    if kind=='paired':plan.update(pair_label=pair,difference_label=opts.levels[1]+' − '+opts.levels[0]+(' ('+opts.unit+')' if opts.unit else ''))
    if not abstract:return plan,[t.name],['Check units, missing observations and the requested contrast or geometry.']
    if kind=='paired':
        from paired_abstract import collect
        spec={**data,'unit':opts.unit,'language':opts.language,'pair_caption':opts.x_label or pair}
        pairs,_,_=collect(root,spec)
        samples=[t.ref(choice['row'],y,choice['original']) for pair in pairs for choice in (pair['before'],pair['after']) if choice is not None and choice['value'] is not None]
        # The full row register remains available in the graphic's data mapping.
        plan['sources'].extend(samples[:8])
        plan['paired_abstract']=spec
        return plan,[t.name],['Check the direction of subtraction and the number of complete pairs.']

    if kind=='paired' or not x or not numeric_x or series:raise ValueError('For an inset choose one numeric x/y series.')
    if not t.name.lower().endswith(('.csv','.tsv')):raise ValueError('For an abstract inset select a CSV/TSV series.')
    from observed_span import observation
    vals=[];holes=0
    for n,row in t.rows:
        xv=observation(row[x]);yv=observation(row[y])
        if xv is None:raise ValueError(f'Missing inset x coordinate at row {n}.')
        if yv is None:holes+=1;continue
        vals.append((n,Decimal(str(yv)),row))
    if not vals:raise ValueError('No numeric observations.')
    hi=max(vals,key=lambda val:val[1]);lo=min(vals,key=lambda val:val[1]);suffix=' '+opts.unit if opts.unit else ''
    zh=opts.language!='en';rows=[('实测最小值' if zh else 'Observed minimum',lo),('实测最大值' if zh else 'Observed maximum',hi)]
    nodes=[{'id':'measure','label':opts.y_label or y,'group':'g1','sources':[t.header_ref(y)]}]
    for k,(label,(n,val,row)) in enumerate(rows,1):
        nodes.append({'id':'v'+str(k),'label':label+' '+format(val,'f')+suffix,'group':'g2','sources':[t.ref(n,y,row[y]),t.ref(n,x,row[x])]})
    count=f'{len(vals)} 个有效观测，{holes} 个缺测' if zh else f'{len(vals)} observed, {holes} missing'
    return {'title':plan['title'],'groups':[{'id':'g1','label':'观测量' if zh else 'Measurement'},{'id':'g2','label':'已测范围' if zh else 'Observed range'}],
            'nodes':nodes,'edges':[{'from':'measure','to':n['id'],'type':'evidence','sources':n['sources']} for n in nodes[1:]],'legend':{'evidence':'原始读数' if zh else 'Measured value'},
            'caption':count,'sources':docs,'inset':{'file':t.name,'header_row':t.header_row,'delimiter':'\t' if t.name.lower().endswith('.tsv') else ',','x':x,'y':y,'xlabel':xlabel,'ylabel':ylabel,'display':'observed-span','unit':opts.unit,'language':'zh' if zh else 'en','title':ylabel}},[t.name],['Extrema describe only the observed range; check tied values in the original table.']

def draft(root,work,mode,opts):
    if mode=='chart':return chart(root,opts)
    if mode=='abstract' and opts.edges and opts.source and opts.y:
        from copy import copy
        graph=copy(opts);graph.source=opts.edges;graph.header_row=1;graph.sheet=None
        phases,original,notes=relations(root,graph,mode)
        measurement,table,extra=chart(root,opts,True)
        if not measurement.get('inset'):raise ValueError('Choose a single observed numeric series to pair with the original workflow.')
        phases.update(study_panel=measurement['inset'],study_panel_sources=measurement['sources'])
        phases['sources']=unique_refs(phases['sources']+measurement['sources'])
        return phases,original+table,notes+extra
    if mode=='abstract' and not opts.edges:return chart(root,opts,True)
    if opts.edges:opts.source=opts.edges
    return relations(root,opts,mode)
