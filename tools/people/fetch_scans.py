"""Download captured people and make them ready for the tools: python fetch_scans.py [KEY ...]

scans.tsv names the captures, the SHA-256 of each zip and what it is used for.
All are from HSRD-100 by Digital Reality Lab, CC BY 4.0. Each goes to
$ATUM_HUMANS/KEY: the mesh, the 16K colour, and color8k.jpg, the smaller colour
that labelling and landmarks read. About 0.3 GB to fetch and 0.4 GB kept a scan.
Scans show real people: keep them, and all that is made of them, out of Git.
"""
import hashlib, os, shutil, sys, urllib.request, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.environ.get('ATUM_HUMANS') or os.path.expanduser('~/.local/share/atum-world/humans')
SITE = os.environ.get('ATUM_SCANS', 'https://huggingface.co/datasets/digitalrealitylab/HSRD-100/resolve/main/data')


def fetch(key, want):
    person, number = key.split('-'); stem = f'{person}-Body-{number}'; to = os.path.join(ROOT, key); mesh = os.path.join(to, stem+'_LOD0.obj'); colour = os.path.join(to, stem+'_LOD0_u0_v0_diffuse.png')
    if not (os.path.exists(mesh) and os.path.exists(colour)):
        os.makedirs(to, exist_ok=True); part = os.path.join(to, '.scan.zip'); sha = hashlib.sha256()
        with urllib.request.urlopen(f'{SITE}/{person}/{stem}/scans/{stem}-Scan-LOD0.zip', timeout=120) as r, open(part, 'wb') as f:
            while block := r.read(1 << 20): f.write(block); sha.update(block)
        if sha.hexdigest() != want: os.remove(part); raise SystemExit(f'{key}: wrong checksum, nothing kept')
        with zipfile.ZipFile(part) as z:
            for name in z.namelist():            # only the files expected, under their own names
                if os.path.basename(name) in (os.path.basename(mesh), os.path.basename(colour)):
                    with z.open(name) as a, open(os.path.join(to, os.path.basename(name)), 'wb') as b: shutil.copyfileobj(a, b)
        os.remove(part)
    small = os.path.join(to, 'color8k.jpg')
    if not os.path.exists(small):
        from PIL import Image
        Image.MAX_IMAGE_PIXELS = None
        with Image.open(colour) as im: im.convert('RGB').resize((8192, 8192), Image.LANCZOS).save(small, quality=93)
    print('ready', key, flush=True)


if __name__ == '__main__':
    with open(os.path.join(HERE, 'scans.tsv')) as f: rows = [r.rstrip('\n').split('\t') for r in f]
    unknown = set(sys.argv[1:])-{r[0] for r in rows}
    if unknown: raise SystemExit('not in scans.tsv: '+', '.join(sorted(unknown)))
    for key, want, _ in rows:
        if not sys.argv[1:] or key in sys.argv[1:]: fetch(key, want)
