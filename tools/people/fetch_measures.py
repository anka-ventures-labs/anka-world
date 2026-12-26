"""Download the body survey that mix.py measures by: python fetch_measures.py

ANSUR II, the US Army's anthropometric survey of 2012: 93 measures of 4,082 men
and 1,986 women, published without names in 2017 and "cleared for unlimited public release"
(memorandum for record of 14 April 2017, in the same archive).
The Army's own page moves about, so it comes from a research archive that
carries the untouched files, and is checked against the hashes below.
"""
import hashlib, io, os, urllib.request, zipfile

ROOT = os.path.join(os.environ.get('ATUM_HUMANS') or os.path.expanduser('~/.local/share/atum-world/humans'), 'survey')
FROM = 'https://zenodo.org/api/records/21414263/files/chiaraf10/anthropometry-sex-differences-prestudy-v1.0.0.zip/content'
FILES = {'ANSUR II MALE Public.csv': 'e468eb5787b8ba6c716a86378cf476ba9bd8c57e09493f0fc65b1b8f33e48db8',
         'ANSUR II FEMALE Public.csv': '4854f4888146c81690b374d07d044008798ae4a21552afb90823ebd64e04b99f'}


def right(name):
    p = os.path.join(ROOT, name); return os.path.exists(p) and hashlib.sha256(open(p, 'rb').read()).hexdigest() == FILES[name]


if __name__ == '__main__':
    os.makedirs(ROOT, exist_ok=True)
    if not all(map(right, FILES)):
        with zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(FROM, timeout=300).read())) as z:
            for n in z.namelist():
                if os.path.basename(n) in FILES: open(os.path.join(ROOT, os.path.basename(n)), 'wb').write(z.read(n))
    bad = [n for n in FILES if not right(n)]; print('wrong checksum: '+', '.join(bad) if bad else 'the survey is there'); raise SystemExit(bool(bad))
