"""Draw a native difference chart from selected record columns, retaining units, original values and row addresses."""
import csv
import math
import re
from decimal import Decimal,InvalidOperation
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_TICK_LABEL_POSITION
from pptx.dml.color import RGBColor
from pptx.util import Pt
from evidence import inside,digest
from casework import write

def add_comparison(slide,prs,root,spec):
    from slides import box
    src=inside(root,spec['file']);rows=[];missing=[]
    with src.open(encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f,delimiter='\t' if src.suffix.lower()=='.tsv' else ',')
        cols=[spec[k] for k in ('category','before','after')]
        if not reader.fieldnames or any(reader.fieldnames.count(col)!=1 for col in cols):raise ValueError('Require three unambiguous source columns for comparison.')
        for n,row in enumerate(reader,2):
            label,old,new=[row[c] for c in cols]
            if any(v is None or not str(v).strip() for v in [label,old,new]):missing.append(n);continue
            try:a,b=Decimal(old.strip().replace('−','-')),Decimal(new.strip().replace('−','-'))
            except InvalidOperation:raise ValueError(f'Non-numeric comparison at source row {n}.')
            if not a.is_finite() or not b.is_finite():raise ValueError(f'Non-finite comparison at row {n}.')
            rows.append({'row':n,'category':label,'before':str(a),'after':str(b),'difference':str(b-a)})
    if not rows:raise ValueError('No complete comparisons.')
    data=CategoryChartData();data.categories=[r['category']+(' '+spec['category_unit'] if spec.get('category_unit') else '') for r in rows]
    series_name=spec.get('label',spec['after']+' − '+spec['before'])+' ('+spec['unit']+')'
    data.add_series(series_name,[float(row['difference']) for row in rows])
    chart=slide.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED,*box(prs,spec.get('box',[.42,.25,.51,.52])),data).chart
    chart.has_legend=False;chart.has_title=True;chart.chart_title.text_frame.text=series_name
    chart.chart_title.text_frame.paragraphs[0].font.size=Pt(15)
    plot=chart.plots[0];plot.gap_width=90;plot.has_data_labels=True
    plot.data_labels.position=XL_LABEL_POSITION.OUTSIDE_END;plot.data_labels.font.size=Pt(11)
    series=plot.series[0]
    series.format.fill.solid();series.format.fill.fore_color.rgb=RGBColor.from_string('296977')
    for j,r in enumerate(rows):
        if Decimal(r['difference'])<0:
            bar=series.points[j];bar.format.fill.solid();bar.format.fill.fore_color.rgb=RGBColor.from_string('AF552F')
    lo=min([0]+[float(q['difference']) for q in rows]);hi=max([0]+[float(q['difference']) for q in rows])
    span=hi-lo or 1
    target=span/5
    base=10**math.floor(math.log10(target))
    stride=base*next(step for step in (1,2,2.5,5,10) if step*base>=target*(1-1e-12))
    padding=span*.1
    chart.value_axis.minimum_scale=math.floor((lo-padding)/stride)*stride if lo<0 else 0
    chart.value_axis.maximum_scale=math.ceil((hi+padding)/stride)*stride if hi>0 else (0 if lo<0 else 1)
    chart.value_axis.major_unit=stride
    chart.value_axis.has_major_gridlines=False;chart.value_axis.tick_labels.font.size=Pt(10)
    chart.category_axis.tick_label_position=XL_TICK_LABEL_POSITION.LOW
    chart.category_axis.tick_labels.font.size=Pt(12)
    return {'source':spec['file'],'sha256':digest(src),'columns':cols,'unit':spec['unit'],'direction':'after minus before',
            'records':rows,'missing_rows':missing}

def timing_review(story,timeline,out):
    records=[]
    for sl,tm in zip(story,timeline):
        text=' '.join(str(sl.get(k) or '') for k in ('notes','transition')).strip()
        units=len(re.findall(r'[\u3400-\u9fff]|[A-Za-z0-9]+(?:[-.][A-Za-z0-9]+)*',text))
        sec=tm['end_s']-tm['start_s']
        records.append({'slide':tm['slide'],'planned_seconds':sec,'speaker_units':units,
                        'speaker_units_per_minute':round(60*units/sec,1) if sec else None,
                        'question':sl.get('qa'),'evidence':[{'file':r.get('file'),'loc':r.get('loc')} for r in sl.get('sources',[])]})
    write(out/'rehearsal.json',{'slides':records,'total_seconds':timeline[-1]['end_s'] if timeline else 0,
          'unit_definition':'One Chinese character or one English word/number in spoken notes and transitions; excludes source citations and audience questions.'})
