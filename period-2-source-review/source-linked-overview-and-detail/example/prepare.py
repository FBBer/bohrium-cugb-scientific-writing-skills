import math
from pathlib import Path
import random
import sys
from PIL import Image,ImageDraw,ImageFilter

output=Path(sys.argv[1])
rng=random.Random(183)
photo=Image.new("RGB",(640,400))
pix=photo.load()
for y in range(photo.height):
    for x in range(photo.width):
        shade=145+22*math.sin((x+2*y)/73)+12*math.sin((x-y)/18)+rng.randrange(-11,12)
        pix[x,y]=(int(shade+21),int(shade+18),int(shade+8))
line=ImageDraw.Draw(photo)
for i in range(75):
    x,y=rng.randrange(18,622),rng.randrange(18,356)
    r=rng.randrange(2,17)
    tone=rng.randrange(99,155)
    line.ellipse((x-r,y-r,x+r,y+r),fill=(tone+14,tone+9,tone))
for x,y,a,b in ((258,183,31,29),(392,246,64,21)):
    line.ellipse((x-a-3,y-b-3,x+a+3,y+b+3),fill=(116,101,88))
    line.ellipse((x-a,y-b,x+a,y+b),fill=(47,51,49))
    line.ellipse((x-a+5,y-b+4,x+a-4,y+b-7),fill=(64,65,62))
photo=photo.filter(ImageFilter.GaussianBlur(.8))
line=ImageDraw.Draw(photo)
line.rectangle((37,365,167,381),fill=(234,229,213))
line.line((42,373,162,373),fill=(36,42,39),width=3)
photo.save(output/"synthetic-section.png")
