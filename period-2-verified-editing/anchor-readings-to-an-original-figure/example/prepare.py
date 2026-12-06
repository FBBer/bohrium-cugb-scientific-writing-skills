from pathlib import Path
import csv
import sys

import pymupdf as f

path=Path(sys.argv[1])
with (path/"depths.csv").open() as stream:
    raw=list(csv.DictReader(stream))
doc=f.open()
p=doc.new_page(width=595,height=625)
p.insert_text((64,58),"Infiltration in a shared observation window",fontsize=20,color=(.14,.25,.23))
p.insert_text((64,80),"Synthetic report for figure traceability",fontsize=11,color=(.33,.42,.41))
p.draw_rect(f.Rect(96,122,489,366),color=(.50,.58,.56),width=.85)
p.insert_text((70,111),"Infiltration depth / mm",fontsize=12,color=(.18,.29,.26))
for v in (0,4,8,12,16):
    y=366-(366-122)*v/16
    p.draw_line((97,y),(488,y),color=(.87,.90,.88),width=.65)
    p.insert_text((74,y+3.5),str(v),fontsize=10,color=(.18,.29,.26))
colors=(("uncovered_mm",(.16,.46,.37),"Uncovered"),("covered_mm",(.27,.39,.58),"Covered"))
for j,(col,c,name) in enumerate(colors):
    points=[]
    for row in raw:
        e=float(row[col])
        x=115+(455-115)*float(row["minute"])/30
        points.append((x,366-(366-122)*e/16))
    p.draw_polyline(points,color=c,width=2.1)
    for item in points:
        p.draw_circle(item,3.4,color=c,fill=c,width=.6)
    x=323+102*j
    p.draw_line((x,146),(x+25,146),color=c,width=2)
    p.insert_text((x+29,150),name,fontsize=9,color=(.18,.29,.26))
for minute in (0,10,20,30):
    x=115+(455-115)*minute/30
    p.draw_line((x,366),(x,372),color=(.16,.28,.25),width=.7)
    p.insert_text((x-4,386),str(minute),fontsize=10,color=(.18,.29,.26))
p.insert_text((270,409),"Elapsed time / min",fontsize=11,color=(.18,.29,.26))
p.insert_text((78,436),"Figure 2. Infiltration depth under two surfaces in the synthetic run.",fontsize=11,color=(.15,.26,.24))
p.insert_text((65,492),"Measurement table: depths.csv. Compare values at the same time point.",fontsize=12,color=(.33,.42,.41))
doc.save(path/"infiltration.pdf")
