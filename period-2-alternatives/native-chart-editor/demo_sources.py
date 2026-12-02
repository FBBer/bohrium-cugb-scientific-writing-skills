"""Materialize the small labelled teaching brief and editable source chart from the example CSV."""
import csv
from pathlib import Path
def chart_deck(folder,name,wrong=False):
    from pptx import Presentation
    from pptx.chart.data import CategoryChartData
    from pptx.enum.chart import XL_CHART_TYPE
    from pptx.util import Inches
    rows=list(csv.DictReader((folder/'wide.csv').open(encoding='utf-8')))
    prs=Presentation()
    slide=prs.slides.add_slide(prs.slide_layouts[5]);slide.shapes.title.text='Monthly observations at Mauna Loa'
    chart=CategoryChartData();chart.categories=[r['month'] for r in rows]
    for year in ['2018','2019']:
        vals=[float(r[year]) for r in rows]
        if wrong and year=='2019':vals[1]+=.25
        chart.add_series(year,vals)
    sh=slide.shapes.add_chart(XL_CHART_TYPE.LINE_MARKERS, Inches(1.1), Inches(1.8), Inches(7.5), Inches(4.2),chart)
    sh.name='Monthly readings';sh.chart.has_legend=True;sh.chart.value_axis.minimum_scale=405
    s=prs.slides.add_slide(prs.slide_layouts[5]);s.shapes.title.text='Source observations (ppm)'
    tab=s.shapes.add_table(len(rows)+1,3, Inches(1.1), Inches(1.75), Inches(7.4), Inches(3.9));tab.name='Observation table'
    for i,vals in enumerate([['Month','2018','2019']]+[[r['month'],r['2018'],r['2019']] for r in rows]):
        for k,v in enumerate(vals):tab.table.cell(i,k).text=v
    prs.save(folder/name)
def brief(folder):
    import fitz
    rows=list(csv.DictReader((folder/'wide.csv').open(encoding='utf-8')))
    with fitz.open() as doc:
        p=doc.new_page(width=520,height=620);p.insert_text((45,74),'Matched months at Mauna Loa',fontsize=22)
        p.insert_textbox(fitz.Rect(45,105,475,355),'Teaching research note. Source: NOAA Global Monitoring Laboratory. The four monthly means from January through April 2018 are compared with the same calendar months in 2019. This small selection does not estimate an annual growth rate.',fontsize=13)
        p=doc.new_page(width=520,height=620);p.insert_text((52,112),'Table 1. Monthly mean CO2 (ppm)',fontsize=17)
        for j,vals in enumerate([['Month','2018','2019','Difference']]+[[r['month'],r['2018'],r['2019'],r['difference_ppm']] for r in rows]):
            for x,txt in zip([56,148,241,337],vals):p.insert_text((x,149+j*29),txt,fontsize=13)
        doc.save(folder/'brief.pdf')
