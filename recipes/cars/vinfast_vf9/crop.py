"""crop.py KEY x0 y0 x1 y1 [out]: a piece of a photograph, enlarged to 1500 pixels, with rulers in the photograph's own pixels."""
import sys
from PIL import Image,ImageDraw,ImageFont
from tools_path import WORK
def load(n): return Image.open(WORK/'ph'/(n+'.jpg')).convert('RGB')
def crop(n,x0,y0,x1,y1,wide=1500):
    k=wide/(x1-x0); c=load(n).crop((x0,y0,x1,y1)).resize((wide,round((y1-y0)*k)),Image.LANCZOS); d=ImageDraw.Draw(c); ft=ImageFont.load_default(13)
    st=next(s for s in (5,10,20,25,50,100,200) if s*k>=70)
    for x in range((x0//st+1)*st,x1,st): d.line(((x-x0)*k,0,(x-x0)*k,c.height),fill=(255,230,0)); d.text(((x-x0)*k+2,1),str(x),fill=(255,0,255),font=ft)
    for y in range((y0//st+1)*st,y1,st): d.line((0,(y-y0)*k,c.width,(y-y0)*k),fill=(255,230,0)); d.text((1,(y-y0)*k+1),str(y),fill=(255,0,255),font=ft)
    return c
if __name__=='__main__':
    n=sys.argv[1]; a=list(map(int,sys.argv[2:6])); (WORK/'crops').mkdir(exist_ok=True)
    crop(n,*a).save(WORK/'crops'/((sys.argv[6] if len(sys.argv)>6 else n)+'.jpg'),quality=88)
