import sys
from PIL import Image,ImageDraw,ImageFont
# grid.py out v x0 y0 x1 y1 step
def g(out,v,x0,y0,x1,y1,st,W=1500):
    im=Image.open(f'../ref/full/{v}.jpg').crop((x0,y0,x1,y1)); s=W/im.width; im=im.resize((W,int(im.height*s)),Image.LANCZOS); d=ImageDraw.Draw(im,'RGBA'); f=ImageFont.load_default(15)
    for x in range(-(-x0//st)*st,x1,st): X=(x-x0)*s; d.line([(X,0),(X,im.height)],fill=(255,255,0,110)); d.text((X+2,1),str(x),fill=(255,0,0),font=f); d.text((X+2,im.height-17),str(x),fill=(255,0,0),font=f)
    for y in range(-(-y0//st)*st,y1,st): Y=(y-y0)*s; d.line([(0,Y),(W,Y)],fill=(255,255,0,110)); d.text((2,Y+1),str(y),fill=(255,0,0),font=f); d.text((W-40,Y+1),str(y),fill=(255,0,0),font=f)
    im.save(out)
a=sys.argv[1:]
for i in range(0,len(a),7): g(a[i],a[i+1],*map(int,a[i+2:i+7]))
