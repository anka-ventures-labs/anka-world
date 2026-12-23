"""Download the captures that clips.json uses, checked against motion.tsv: python fetch_motion.py
They go to $ATUM_HUMANS/motion/fbx and motion/cmu. Then, once:
godot --headless --path STAGE --script godot/clips.gd -- $ATUM_HUMANS/motion/fbx $ATUM_HUMANS/motion/raw
"""
import concurrent.futures, hashlib, os, urllib.parse, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(os.environ.get('ATUM_HUMANS') or os.path.expanduser('~/.local/share/atum-world/humans'), 'motion')


def get(row):
    path, want, url = row.rstrip('\n').split('\t'); to = os.path.join(ROOT, path)
    if not os.path.exists(to):
        data = urllib.request.urlopen(urllib.parse.quote(url, safe=':/'), timeout=120).read(); os.makedirs(os.path.dirname(to), exist_ok=True)
        with open(to, 'wb') as f: f.write(data)
    with open(to, 'rb') as f: ok = hashlib.sha256(f.read()).hexdigest() == want
    return None if ok else path


if __name__ == '__main__':
    with open(os.path.join(HERE, 'motion.tsv')) as f, concurrent.futures.ThreadPoolExecutor(8) as pool: bad = [x for x in pool.map(get, f) if x]
    print('wrong checksum: '+', '.join(bad) if bad else 'all captures are there')
    raise SystemExit(bool(bad))
