"""Atum contact Foley. Generate a dry mono kit and stereo review tracks.
All excitation, resonances and spaces are synthesized from scratch. No samples.
Run with Python, NumPy and SciPy. First argument is a scratch output folder.
"""
from pathlib import Path
import io
import sys
import numpy as np
from scipy import signal
from scipy.io import wavfile
from scipy.ndimage import maximum_filter1d, uniform_filter1d

if len(sys.argv) != 2:
    raise SystemExit("usage: python tools/impact_audio.py OUTPUT_DIRECTORY")
OUT = Path(sys.argv[1])
KIT = OUT / 'kit'
KIT.mkdir(exist_ok=True, parents=True)
SR = 48000
HIT = 1.0
U = np.random.default_rng(10493)
random = U.uniform

def time(duration):
    return np.arange(round(duration*SR))/SR

def noise(t, lo, hi, order=2):
    white = U.normal(size=t.size)
    filt = signal.butter(order, [lo, hi], 'bandpass', fs=SR, output='sos')
    x = signal.sosfilt(filt, white)
    return x/max(.001, x.std())

def contour(t, samples, std=1):
    knots = int(t.size/SR * samples) + 2
    return np.interp(t, np.linspace(0,t[-1],knots), U.normal(scale=std, size=knots))

def env(t, decay, rise=.00025):
    return np.exp(-t/decay)*(-np.expm1(-t/rise))

def oscillation(hz):
    return np.sin(np.cumsum(hz)*(2*np.pi/SR))

def headroom(x, gain):
    # Saturate only the highest local peaks before mixing.
    return gain*np.tanh(x*(1.75/np.max(abs(x)))) / .94138

def add(y, x, offset, gain=1):
    i = round(offset*SR)
    n = min(len(x), len(y)-i)
    if n > 0:
        y[i:i+n] += x[:n]*gain

def body(f, depth, length):
    # Early cavity pressure, then a less coherent bass resonance.
    t = time(length*7)
    p = np.sin(2*np.pi*(t*f + depth*.016*(-np.expm1(-t/.016))))
    return (p + .82*noise(t,30,2.4*f))*env(t,length,.001)

def contact():
    t = time(.68)
    x = 0*t
    add(x, body(76,129,.058),0,.84)
    add(x, body(51,49,.082),.021,.69)
    x += .77 * noise(t,180,1300)*env(t,.023)
    x += .51 * noise(t,1100,11000)*env(t,.009)
    for f in [112,164,217,313,360,481,623,913,1640,2450]:
        d = random(.05,.115)*np.sqrt(170/f)
        x += .28*np.sin(2*np.pi*t*f)*env(t,d)
    return headroom(x,.91)

def buckle():
    # Successive local failures, each with a short, flexing resonant tail.
    t = time(.91)
    x = .075*noise(t,130,530)*env(t,.215,.015)
    for start in np.r_[.002,.012,.027,.078,U.exponential(.148,83)]:
        v = time(.26)
        width = random(.002,.018)
        f = random(130,800)
        y = noise(v,95, random(1100,6500))*env(v,width)
        for _ in range(3):
            ff = f * random(.65,2.8)
            y += random(.12,.47)*oscillation(ff*(1 + random(-.28,.23)*np.minimum(v/.1,1)))*env(v,width*2.6)
        volume = random(.08,.38) * np.exp(-start/.32)
        add(x,y,start,volume)
    for start in [.045,.112,.182,.366]:
        add(x,body(random(91,185),140,.033),start,.24)
    return headroom(x,.73)

def glass():
    # Fracture pulse, then short high inharmonic rings hitting pavement.
    t = time(2.46)
    x = .65*noise(t,3200,16000)*env(t,.019)
    x += .30*noise(t,700,10200)*env(t,.065,.002)
    for start in U.gamma(1.65,.235,370):
        v = time(.078)
        f = random(2100,7900)
        d = random(.0015,.013)
        y = (np.sin(v*f*6.283) + .63*np.sin(v*f*9.854) + .33*np.sin(v*f*14.132))*env(v,d,.0001)
        y += U.normal(size=v.size)*env(v,d*.23,.0001)
        volume = random(.017,.29)*np.exp(-start/1.22)
        add(x,y,start,volume)
        add(x,y,start+random(.013,.065),volume*.41)
    return headroom(x,.40)

def rubble():
    # Fractured masonry landing in clumps, some pieces bouncing twice.
    t = time(2.81)
    x = .058*(noise(t,137,1500)+.57*noise(t,1130,8300))*env(t,.75,.064)
    for a in range(222):
        start = U.gamma(2.0,.36)
        mass = random()**3
        v = time(.12)
        d = random(.004,.013)
        f = (1.14-mass)*random(640,1540)
        y = .58*noise(v,80,min(f*2.4+300,4000))*env(v,d)
        y += .24*np.sin(6.283*v*f)*env(v,d*.91)
        y += .54*noise(v,540,8500)*env(v,d*.41)
        level = (.025 + .45*mass)*random(.2,1.0)*np.exp(-start/1.8)
        dt = random(.06,.19)
        for i in range(3):
            add(x,y,start,level)
            level *= .43
            start += dt
            dt *= .62
    return headroom(x,.44)

def scrape():
    t = time(1.57)
    x = .23*noise(t,160,1650) + .17*noise(t,1160,8400)
    for f in [376,620,907,1511,2560]:
        x += .145*oscillation(f*(1 + contour(t,13,.032)+contour(t,420,.05)))
    x *= np.clip(.64+contour(t,73,.4),.01,2)*env(t,.52,.026)
    for start in U.uniform(.03,1,130):
        v = time(.032)
        y = U.normal(size=v.size)*env(v,.001)
        add(x,y,start,random(.016,.14)*np.exp(-start))
    return headroom(x,.39)

def panel():
    t = time(.59)
    x = .41*noise(t,150,4200)*env(t,.017) + .23*noise(t,1240,10300)*env(t,.021)
    for f in [156,233,330,415,628,1093,1259,1734,1984,2311,3573]:
        x += random(.018,.09)*np.sin(6.283*f*t)*env(t,random(.008,.022))
    out = 0*time(1.14)
    for t0, vol in [(0,1),(.12,.54),(.195,.4),(.235,.23),(.266,.13),(.288,.08),(.31,.06)]:
        add(out,x,t0,vol)
    return headroom(out,.24)

def slide():
    t = time(1.92)
    speed = 1 - .14*t + contour(t,6,.043)
    x = .34*noise(t,410,2210) + .31*noise(t,980,5300)
    for f in [755,822,1452]:
        x += random(.18,.34)*oscillation(f*(speed+contour(t,65,.02)+contour(t,2100,.085)))
    x *= np.clip(1 + contour(t,28,.27),.09,2)
    x *= np.interp(t,[0,.08,.39,.91,1.46,1.92],[0,.96,.82,.59,.27,0])
    return headroom(x,.223)

def blast():
    t = time(2.97)
    x = .99*noise(t,700,14700)*env(t,.013,.00012)
    x += .98*noise(t,119,2700)*env(t,.042)
    x += .78*noise(t,67,404)*env(t,.12)
    x += .45*noise(t,24,152)*env(t,.31,.003)
    x += .215*noise(t,34,78)*env(t,.55,.047)
    x += .105*noise(t,75,1790)*env(t,.49,.01)
    add(x,body(47,159,.112),.004,.96)
    add(x,body(34,98,.27),.044,.71)
    for start in [.073,.14,.28,.42,.56,.93,1.31]:
        add(x,body(random(38,75),89,.099),start,random(.08,.38)*np.exp(-start*1.71))
    return headroom(x,.98)

def air():
    # Nearby EV approach and road bed. No combustion sound.
    t = time(1.6)
    gain = np.interp(t,[0,.16,.6,.88,1,1.05,1.2,1.6],[.105,.19,.39,.79,1,.72,.28,0])
    x = .38*noise(t,94,510)+.34*noise(t,28,153)+.29*noise(t,468,2930)+.115*noise(t,2180,7400)
    f = np.interp(t,[0,.69,1,1.06,1.6],[516,565,563,351,183])
    x += .18*oscillation(f)+.06*oscillation(f*2.03)+.14*oscillation(f*.24)
    x *= gain*(1+contour(t,8,.065))
    return headroom(x,.124)

def export(name, x):
    # A .wav.bin is a PCM WAV, loaded from its bytes as in the Atum sound banks.
    buf = io.BytesIO()
    wavfile.write(buf, SR, (np.clip(x,-1,1)*32767).astype('<i2'))
    (KIT/(name+'.wav.bin')).write_bytes(buf.getvalue())

def pitch(x, rate):
    return np.interp(np.arange(0,len(x)-1,rate),np.arange(len(x)),x)

def timber():
    t = time(.96)
    x = 0*t
    add(x,body(159,85,.04),0,.82)
    for dt in sorted(U.gamma(1.12,.058,34)):
        a = time(.135)
        f = random(165.,780.)
        tap = (np.sin(a*f*6.283) + .72*np.sin(a*f*16.72) + .65*noise(a,1400,8700))
        add(x,env(a,.011)*tap,dt,random(.07,.69))
    return headroom(x,.87)

def render(name, sounds, fast):
    t = time(6 if name=='house' else 4)
    output = np.zeros((len(t),2))
    def place(clip, delay=0, gain=1, pan=0, rate=1):
        x = pitch(sounds[clip],rate)*gain
        for channel,side in enumerate([-1,1]):
            amp = np.sqrt((1+side*pan)*.5)
            add(output[:,channel],x,HIT+delay+max(0,-side*pan)*.00048,amp)
    if name not in ('blast','house','window','flight','timber','freight'):
        place('approach',-1,1.15 if fast else .87,-.29)
        place('contact',0,1.12 if fast else .96,0,.94 if fast else 1.075)
        place('buckle',.009,1.07,.15,random(.88,1.13))
        place('panel',.42,.31,.37,.78)
        place('panel',.83,.27,-.41,1.12)
    if name == 'rear':
        place('slide',.014,.40,.21,1.63)
        place('scrape',.025,.29,-.19,1.52)
        place('panel',1.48,.23,.41,.84)
    elif name == 'side':
        place('glass',.023,.89,-.30)
        place('glass',.092,.45,.45,.87)
        place('buckle',.102,.34,-.21,.76)
        place('slide',.074,.82,.24,.87)
        place('scrape',.016,.62,-.09,.84)
        place('panel',1.64,.37,.47,.63)
    elif name == 'offset':
        place('glass',.037,.44,-.42)
        place('slide',.031,.68,-.34,.87)
        place('scrape',.029,.71,.28,.84)
        place('panel',1.31,.47,-.58,.83)
    elif name == 'wall':
        place('glass',.087,.48,.13)
        place('rubble',.047,.97,-.30,1.11)
        place('rubble',.22,.64,.38,.81)
        place('scrape',.072,.51,.1,.89)
        place('buckle',.24,.48,.25,.76)
    elif name == 'roll':
        place('slide',-.68,.88,-.37)
        place('scrape',.097,.56,-.22)
        place('contact',.63,.93,.12,.77)
        place('buckle',.639,.65,.15,.81)
        place('glass',.649,.88,.18,.87)
        place('contact',1.19,.78,.42,1.09)
        place('scrape',1.22,.78,.51,.82)
        place('panel',1.76,.62,.46)
    elif name == 'blast':
        place('blast',0,1.47)
        place('glass',.051,.65,.39,.91)
        place('rubble',.053,.96,-.42)
        place('rubble',.46,.74,.46,.83)
        place('buckle',.084,.60,.22,.71)
        place('contact',.58,.47,.14,.70)
        place('panel',.77,.56,.46,.69)
        place('panel',1.45,.35,-.40)
    elif name == 'house':
        place('blast',0,1.03,-.18,1.09)
        place('glass',.01,.67,.28,.99)
        for delay, pan, gain, speed in [(0,-.24,.77,1.),(.33,.36,.7,.84),(.85,-.46,.43,1.13),
                                      (1.71,.28,.58,.85),(2.13,-.22,.97,.6),(2.61,.33,.96,.79),
                                      (2.91,-.44,.78,1.15),(3.38,.12,.42,1.22)]:
            place('rubble',delay,gain,pan,speed)
        for delay in (1.73,2.18,2.62,2.98):
            place('contact',delay,.71,random(-.4,.4),random(.48,.74))
    elif name == 'window':
        place('timber',-.60,.32,-.12,2.35)
        place('glass',-.599,.19,-.15,2.32)
        place('contact',0,.40,-.1,1.95)
        place('glass',.004,1.16,-.1,.91)
        place('glass',.26,.67,.34,1.12)
        place('glass',.54,.48,-.52,1.25)
    elif name in ('freight','timber'):
        if name=='freight':
            place('approach',-1,1.05,-.32)
            place('slide',.33,.46,.31,1.11)
        place('contact',0,.76,-.1,1.17)
        for d in [0.,.06,.14,.28,.41,.64,1.06]:
            place('timber',d,1./(1.+4.*d),random(-.6,.6),random(.61,1.46))
    elif name == 'stop':
        place('glass',.049,.46,-.16,.96)
        place('buckle',.069,.54,.1,.77)
        place('scrape',.14,.4,.22,1.12)
    elif name == 'convoy':
        place('glass',.07,.52,.34,.96)
        place('slide',.08,.74,-.24,.86)
        place('scrape',.14,.55,.14,.93)
    elif name == 'flight':
        place('blast',0,1.13,-.31)
        place('glass',.025,.68,-.22)
        place('buckle',.077,.52,-.14,1.26)
        place('panel',.54,.69,-.59)
        place('contact',1.14,.97,.36,.88)
        place('buckle',1.17,.75,.27,.83)
        place('contact',1.89,.66,.31,.87)
        place('slide',1.94,.38,.32,1.2)
    # Outdoor early reflections and scattering from surrounding surfaces.
    for channel in [0,1]:
        v = time(1.75)
        ir = U.normal(size=len(v))*np.exp(-v/.259)*(v>.034)
        ir = ir * (.36 / np.linalg.norm(ir))
        for d, a in [(.011,.31),(.026,-.16),(.043,.15),(.093,-.12),(.153,.092),(.264,.045)]:
            ir[round((d+random(-.002,.002))*SR)] += a
        ir = signal.sosfilt(signal.butter(1,4500,fs=SR,output='sos'),ir)
        mono = output[:,channel]
        mono += signal.oaconvolve(mono,ir)[:len(t)]
        mono += .0021*noise(t,88,1280)+.0019*noise(t,40,170)
    # Light bus compression with a lookahead. Keep a sharp crest at contact.
    output = signal.sosfilt(signal.butter(2,32,'high',fs=SR,output='sos'),output,axis=0)
    peak = np.max(abs(output),axis=1)
    follower = maximum_filter1d(peak,size=2160,origin=734)
    sidechain = uniform_filter1d(follower,size=480)
    output *= (1/np.maximum(.17,sidechain)**.31)[:,None]
    output = .86*np.tanh(output*1.28)
    output *= np.interp(t,[0,.04,t[-1]-.22,t[-1]],[0,1,1,0])[:,None]
    wavfile.write(OUT/(name+'.wav'),SR,(output*32767).astype('<i2'))
    print(name, 'RMS dB by half-second', np.round(10*np.log10(np.mean(output.reshape(8,-1)**2,axis=1)),1))

if __name__=='__main__':
    sounds = {f.__name__:f() for f in [air, contact, buckle, glass, rubble, panel, scrape, slide, blast]}
    sounds['approach'] = sounds.pop('air')
    for key, x in sounds.items():
        export(key, x)
    for name in ['rear','offset','side','wall','blast','roll']:
        render(name,sounds,name!='rear')
    sounds['timber'] = timber()
    for name in ['house','window','timber','freight','stop','convoy','flight']:
        render(name,sounds,True)
