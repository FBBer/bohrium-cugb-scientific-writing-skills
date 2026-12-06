import json
from pathlib import Path
import sys
import pymupdf as f

folder=Path(sys.argv[1])
raw=json.loads((folder/"pages.json").read_text(encoding="utf8"))
doc=f.open()
blue=(.25,.40,.58)
green=(.15,.48,.39)
for i,values in enumerate(raw["samples"]):
    page=doc.new_page(width=595,height=700)
    page.insert_text((56,62),"Water temperature records | teaching paper",fontsize=19,color=(.12,.23,.21))
    page.insert_text((56,108),"Untouched source panel",fontsize=11,color=(.27,.37,.39))
    page.draw_rect(f.Rect(137,164,519,385),color=(.61,.68,.65),width=0.7)
    for t in range(18,29,2):
        y=385-(t-18)*22.1
        page.draw_line((137,y),(519,y),color=(.86,.90,.86),width=.65)
        page.insert_text((116,y+3),str(t),fontsize=10,color=(.18,.28,.27))
    for j in range(4):
        x=137+j*382/3
        page.draw_line((x,164),(x,385),color=(.86,.90,.86),width=.65)
        page.insert_text((x-4,402),str(j*10),fontsize=10,color=(.18,.28,.27))
    page.insert_text((276,423),"Elapsed time / min",fontsize=12,color=(.18,.28,.27))
    page.insert_text((113,146),"Water temperature / deg C",fontsize=12,color=(.18,.28,.27))
    pts=[(137+j*382/3,385-(v-18)*22.1) for j,v in enumerate(values)]
    c=green if i==0 else blue
    page.draw_polyline(pts,color=c,width=2.3)
    for q in pts:
        page.draw_circle(q,3.8,color=c,fill=c,width=.5)
    page.insert_text((101,448),raw["caption"][i],fontsize=10,color=(.17,.27,.25))
    page.insert_text((56,490),"Source note: synthetic measurement series.",fontsize=11,color=(.27,.37,.39))
doc.save(folder/"teaching-paper.pdf")
