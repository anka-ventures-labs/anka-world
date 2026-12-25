"""What somebody without clothes of their own gets first: python dress.py NAME [show]

Reads body.png: the colours of top and trousers, and how broad the trouser legs are at the knee and the shin beside the leg inside them.
Writes a pair of trousers of that cut into wardrobe.json and library.json (`NAME_trousers`), and NAME/look.json, the whole of what is worn,
as stage.gd and a game take it: the close shirt `snug`, those trousers, plain shoes. A stand-in, not their outfit: what the pictures show is
only copied in colour and cut. A skirt is seen and said, and trousers are made instead.
"""
import json
import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CUT = {'meta.bottom': 'Pants', 'meta.wb': 'StraightWB', 'waistband.width': .17, 'waistband.waist': 1., 'pants.length': .87, 'pants.width': .96, 'pants.flare': .64, 'pants.rise': .72}


def trousers(knee, shin):
    """Cloth over leg, at the knee and at the shin, as shares -> kind, cut and `knee` for patterns.py."""
    flared = shin > 1.55 and shin > knee*1.15; skinny = shin < 1.22; k = 'flared' if flared else 'skinny' if skinny else 'straight'
    return k, {**CUT, **{'flared': {'pants.flare': .8, 'pants.length': .9}, 'skinny': {'pants.flare': .6, 'pants.width': .94}, 'straight': {'pants.width': 1.}}[k]}, {'flared': {'narrow': .74, 'hem': 1.12}, 'skinny': {'narrow': .8, 'hem': .72}, 'straight': {'narrow': .84, 'hem': .95}}[k]


def seen(NAME):
    """Colours (RGB) and shares out of body.png."""
    from outfit import Scene, regions, across
    s = Scene(NAME); r = regions(s); tone = lambda n: [int(v) for v in np.median(np.vstack([s.rgb[r[i][n]] for i in (0, 2)]), 0)]; share = {'knee': [], 'shin': []}
    for i in (0, 2):
        bare = s.bare(i)
        for q in ('Left', 'Right'):
            B, C = s.J[q+'LowerLeg'], s.J[q+'Foot']
            for n, p in (('knee', B), ('shin', B*.40+C*.60)): x, y = s.at(p, i); a, b = across(r[i]['legs'], y, x); c, d = across(bare, y, x); share[n].append((b-a)/(d-c))
    get = lambda n: float(np.nanmedian(share[n]))
    # a skirt or shorts: the cloth ends well above the ankles. At its hem a skirt is one piece from side to side
    m = r[0]['legs']; low = np.nonzero(m.sum(1) > 6)[0].max(); ankle = float(np.mean([s.at(s.J[q+'Foot'], 0)[1] for q in ('Left', 'Right')])); short = ankle-low > 18*s.px; mid = int(round(s.at(s.J['Hips'], 0)[0])); one = m[int(low-4*s.px):int(low-1.5*s.px), mid-3:mid+4].mean() > .5
    return dict(top=tone('top'), legs=tone('legs'), knee=get('knee'), shin=get('shin'), skirt=bool(short and one), short=bool(short))



def last(s, at, key, value):
    """key: value as the last of the flat list that begins behind `at`. Never as the first: shared clothes are cut on whoever is first."""
    end = s.index('}', at); return s[:end].rstrip()+', "%s": "%s"' % (key, value)+s[end:]


def enlist(NAME, legs, how, man):
    """Into the lists: only what is missing. The files are written as they were, one garment a line in library.json."""
    p = os.path.join(HERE, 'wardrobe.json'); w = json.load(open(p)); w['garments'][legs] = how; json.dump(w, open(p, 'w'), indent=1); p = os.path.join(HERE, 'library.json'); s = open(p).read(); L = json.loads(s)
    if legs not in L['garments']: a = '  "plimsoll": {"from"'; assert s.count(a) == 1; s = s.replace(a, '  "%s": {"from": "hung", "name": "%s", "slot": "legs", "rough": 0.87, "hem": 2, "for": ["%s"], "parts": ["trunk", "leg"]},\n' % (legs, legs, NAME)+a)
    for g, q in L['garments'].items():
        if q.get('folds') and NAME not in q['folds']: s = last(s, s.index('"folds": {', s.index('  "%s": {' % g)), NAME, 'HSR0040-086_top' if man else 'HSR0028-093_top')
    for part, k in (('bodies', NAME), ('hair', NAME+'_hair')):
        if NAME not in L[part].values(): s = last(s, s.index('"%s": {' % part), k, NAME)
    json.loads(s); open(p, 'w').write(s)


def built_like(t):
    """Whose body the fit begins at: a hip much broader than the waist begins at the one, else at the other."""
    return 'theo' if t.get('hip_cm', 1.4)/t.get('waist_cm', 1.) < 1.3 else 'zuri'


if __name__ == '__main__':
    from scan import ROOT, settings
    NAME = sys.argv[1]; os.chdir(ROOT+'work'); q = seen(NAME); k, cut, knee = trousers(q['knee'], q['shin']); denim = q['legs'][2] >= q['legs'][0]; print(NAME, 'wears a skirt: trousers instead' if q['skirt'] else 'wears shorts: trousers instead' if q['short'] else f'wears {k} trousers', {a: round(b, 2) if isinstance(b, float) else b for a, b in q.items()}); legs = NAME+'_trousers'; man = settings(NAME)['picture']['like'] == 'theo'
    if 'show' in sys.argv[2:]: raise SystemExit
    enlist(NAME, legs, {'cut': cut, 'cloth': 'denim' if denim else 'twill', 'hang': {'waist': ['waist', -4.], 'foot': .3, 'heavy': 300, 'held': 1.}, 'look': 'jeans' if denim else 'chinos', 'color': q['legs'], 'for': [NAME], 'knee': knee}, man); L = json.load(open(os.path.join(HERE, 'library.json')))
    json.dump({'body': NAME, 'moves': 'm' if man else 'f', 'hair': next(h for h, n in L['hair'].items() if n == NAME), 'under': 'snug', 'legs': legs, 'feet': 'plimsoll', 'dye': {'under': '%02x%02x%02x' % tuple(q['top'])}}, open(ROOT+NAME+'/look.json', 'w'))
