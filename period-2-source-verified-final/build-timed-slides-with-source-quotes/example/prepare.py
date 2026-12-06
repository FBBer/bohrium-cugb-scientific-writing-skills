INPUT = 'readings.csv'
TITLE = 'Three readings under a shared condition'
CAPTION = 'Figure 1. Three original readings from the sample detector.'
PDF = 'article.pdf'
AXIS = 'Illuminance / lx'


from pathlib import Path
import csv
import sys
import pymupdf as f

path=Path(sys.argv[1])
with (path / INPUT).open() as source:
    values=list(csv.DictReader(source))
doc=f.open()
p=doc.new_page(width=595,height=625)
p.insert_text((62,59),TITLE,fontsize=19,color=(.14,.25,.23))
p.insert_text((62,83),"Synthetic source report",fontsize=11,color=(.28,.36,.34))
p.insert_text((73,136),AXIS,fontsize=12,color=(.18,.27,.25))
B=(120,369); w=362;h=218
maximum=max(float(q["value"]) for q in values)*1.25
for i in range(6):
    y=B[1]-h*i/5
    p.draw_line((B[0],y),(B[0]+w,y),color=(.84,.88,.85),width=.8)
    p.insert_text((84,y+4),f"{maximum*i/5:.2f}",fontsize=10,color=(.18,.27,.25))
for j,a in enumerate(values):
    v=float(a["value"]);x=B[0]+w*(j+1)/(len(values)+1);y=B[1]-h*v/maximum
    c=((.25,.39,.59),(.15,.47,.38),(.63,.29,.20))[j%3]
    p.draw_rect(f.Rect(x-31,y,x+31,B[1]),color=c,fill=c,width=.8)
    p.insert_text((x-12,y-12),a["value"],fontsize=12,color=c)
    p.insert_text((x-31,392),a["name"],fontsize=11,color=(.18,.27,.25))
p.insert_text((66,429),CAPTION,fontsize=11,color=(.2,.28,.26))
p.insert_text((66,481),"Both groups were recorded under the same stated condition.",fontsize=11,color=(.2,.28,.26))
doc.save(path / PDF)
