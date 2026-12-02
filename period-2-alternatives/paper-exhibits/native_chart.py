"""Create an editable category chart, with the source row of every embedded workbook value."""
import csv,math
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE,XL_LEGEND_POSITION
from pptx.util import Pt
from evidence import inside
def insert(slide,prs,spec,root,box):
    from slides import box as coords
    path=inside(root,spec['file'])
    with path.open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f,delimiter=spec.get('delimiter',',')))
    cat=spec['category'];series=spec['series']
    if not rows or not series:raise ValueError('Empty chart data.')
    data=CategoryChartData();data.categories=[r[cat] for r in rows];links=[]
    for name in series:
        vals=[None if r[name].strip()=='' else float(r[name]) for r in rows]
        if any(x is not None and not math.isfinite(x) for x in vals):raise ValueError('Nonfinite chart value')
        data.add_series(spec.get("series_labels",{}).get(name,name),vals);links.extend({'file':spec['file'],'record':n,'field':name,'category':r[cat],'raw':r[name],'value':v} for n,(r,v) in enumerate(zip(rows,vals),1))
    types={'bar':XL_CHART_TYPE.COLUMN_CLUSTERED,'line':XL_CHART_TYPE.LINE_MARKERS}
    obj=slide.shapes.add_chart(types[spec.get('kind','bar')],*coords(prs,box),data)
    obj.name=spec.get('name','Data chart');ch=obj.chart
    ch.has_legend=len(series)>1
    if ch.has_legend:ch.legend.position=XL_LEGEND_POSITION.BOTTOM;ch.legend.include_in_layout=False
    ch.value_axis.has_title=bool(spec.get('unit'))
    if spec.get('unit'):ch.value_axis.axis_title.text_frame.text=spec['unit']
    if spec.get('chart_title'):
        ch.has_title=True;ch.chart_title.text_frame.text=spec['chart_title']
    if spec.get('category_axis_title'):
        ch.category_axis.has_title=True;ch.category_axis.axis_title.text_frame.text=spec['category_axis_title']
    ch.font.size=Pt(13)
    return links
