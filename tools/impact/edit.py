"""Cut the captured Godot JPG sequences into review reels. No interpolation.
Usage: python tools/impact/edit.py CAPTURE_DIR AUDIO_DIR OUTPUT_DIR [comparison|destruction|district|road]
Requires Pillow, FFmpeg, Liberation Sans and DejaVu Sans Mono.
"""
import sys, subprocess, wave
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

shots, audio, out = map(Path,sys.argv[1:4])
out.mkdir(parents=True,exist_ok=True)
slate={
    'rear':('Centered rear impact', '50 km/h', 'Watch the lateral shift of the silver car.'),
    'offset':('Offset rear impact', '70 km/h', 'Watch both cars turn after contact.'),
    'side':('Side impact', '70 km/h', 'Follow the silver car as it spins.'),
    'blast':('Parked car blast', 'JOLT  /  3D', 'Door release, body roll and landing'),
    'wall':('Masonry impact', '70 km/h', 'Front crush and loss of support'),
    'roll':('Curb trip', '39 km/h lateral', 'Suspension unload and side landing'),
    'house':('Two-storey collapse', 'MASONRY', 'Watch the roof after the front supports disappear.'),
    'window':('Shop window', 'GLASS', 'The first hit cracks the pane. The second opens it.'),
    'timber':('Crate against a barrier', 'TIMBER', 'A steel ball strikes the boards.'),
    'freight':('Loose cargo', '62 km/h', 'Follow the splinters and the boxes lifted by the hood.'),
    'stop':('Full-width barrier', '56 km/h', 'Watch the hood fold and the front suspension rebound.'),
    'convoy':('Street collision', '84 km/h', 'Both cars switch to 3D physics at contact.'),
    'flight':('Off-centre blast', 'STREET TEST', 'The side load tears the front door free.')
}
orange='#ff8049'
cyan='#70ecdc'
white='#f3f4ee'
gray='#a8b5be'
ink='#10151a'
@lru_cache
def font(sz,bold,mono):
    name='DejaVuSansMono.ttf' if mono else ('LiberationSans-Bold.ttf' if bold else 'LiberationSans-Regular.ttf')
    return ImageFont.truetype(name,sz)
def label(draw,x,y,txt,sz,fill=white,bold=False,mono=False,anchor='lm'):
    draw.text((x,y),txt,font=font(sz,bold,mono),fill=fill,anchor=anchor)
def make_video(name,items,compare,section='DESTRUCTION'):
    w=896; h=1152 if compare else 648
    track=bytearray()
    cuts={}
    for key in items:
        full=180 if key=='house' else 120
        start=7 if key=='window' else 15
        count=120 if key=='house' else 60
        cuts[key]=(full,list(range(full))+[start+i//2 for i in range(count*2)])
        with wave.open(str(audio/(key+'.wav')),'rb') as file:
            assert (file.getnchannels(),file.getframerate(),file.getsampwidth())==(2,48000,2)
            samples=file.readframes(1600*full)
            assert len(samples)==6400*full
            track+=samples
            replay=subprocess.run(['ffmpeg','-loglevel','error','-f','s16le','-ar','24000','-ac','2','-i','-',
                 '-af',f'afade=in:d=0.06,afade=out:st={count/15-.4}:d=0.4,volume=0.84','-ar','48000','-f','s16le','-'],
                 input=samples[start*6400:(start+count)*6400],stdout=subprocess.PIPE,check=True)
            track+=replay.stdout
    with wave.open(str(out/(name+'.wav')),'wb') as af:
        af.setnchannels(2);af.setsampwidth(2);af.setframerate(48000);af.writeframes(track)
    enc=subprocess.Popen(['ffmpeg','-nostdin','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r','30','-i','-',
        '-i',str(out/(name+'.wav')),'-c:v','libx264','-threads','3','-crf','16','-preset','veryfast','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','faststart',str(out/(name+'.mp4'))],stdin=subprocess.PIPE)
    for n,key in enumerate(items,1):
        title,speed,hint=slate[key]
        full,seq=cuts[key]
        for i,frame in enumerate(seq):
            pic=Image.new('RGB',(w,h),ink)
            draw=ImageDraw.Draw(pic)
            tint=cyan if i<full else orange
            label(draw,22,21,'ATUM   /   '+('VEHICLE CONTACT' if compare else section)+'     %02d / %02d'%(n,len(items)),15,gray,mono=True)
            label(draw,20,58,title,34,bold=True)
            label(draw,872,22,speed,17,white,mono=True,anchor='rm')
            label(draw,872,57,'1×   REAL TIME' if i<full else '½×   REPLAY',20,tint,bold=True,anchor='rm')
            for j,version in enumerate(('old','new') if compare else ('new',)):
                y=87+j*508
                with Image.open(shots/version/(key+'%03d.jpg'%frame)) as src:
                    assert src.size==(896,504)
                    pic.paste(src,(0,y))
                if compare:
                    draw.rectangle((0,y,124,y+33),fill=ink)
                    draw.rectangle((0,y,5,y+33),fill=gray if j==0 else cyan)
                    label(draw,15,y+16,'ORIGINAL' if not j else 'REVISED',17,white if not j else cyan,True)
            draw.rectangle((0,h-53,w,h-50),fill='#2b373f')
            draw.rectangle((0,h-53,round(w*((i+1)/full if i<full else (i+1-full)/(len(seq)-full))),h-50),fill=tint)
            label(draw,20,h-25,hint,20,white)
            label(draw,872,h-25,'T %+.2f s'%((frame-30)/30),17,gray,mono=True,anchor='rm')
            enc.stdin.write(pic.tobytes())
    enc.stdin.close()
    assert enc.wait()==0
if len(sys.argv)<5 or sys.argv[4]=='comparison':
    make_video('Atum-Collisions',['rear','offset','side'],True)
if len(sys.argv)<5 or sys.argv[4]=='destruction':
    make_video('Atum-Destruction',['blast','wall','roll'],False)

if len(sys.argv)<5 or sys.argv[4]=='district':
    make_video('Atum-Buildings-and-Objects',['house','window','timber','freight'],False,'STRUCTURES')
if len(sys.argv)<5 or sys.argv[4]=='road':
    make_video('Atum-Vehicle-Physics',['stop','convoy','flight'],False,'VEHICLE PHYSICS')
