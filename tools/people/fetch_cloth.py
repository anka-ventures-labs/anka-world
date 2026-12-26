"""Pictures of real cloth for fabric.py: python fetch_cloth.py

Four CC0 materials of ambientCG and ShareTextures, taken out of the MatSynth
dataset (https://huggingface.co/datasets/gvecchio/MatSynth), which says of each who made it and
how. Only their part of the dataset is read, some 300 MB. Needs pyarrow and
requests. A refusal for too many requests goes away after some minutes.
Writes $ATUM_HUMANS/cloth/NAME_basecolor.png and NAME_height.png, 4096 wide.
"""
import hashlib, io, json, os
import pyarrow.parquet as pq, requests
ROOT = os.path.join(os.environ.get('ATUM_HUMANS') or os.path.expanduser('~/.local/share/atum-world/humans'), 'cloth/')
FROM = 'https://huggingface.co/datasets/gvecchio/MatSynth/resolve/5d5c84bbaf19fbdf64c617073a719e97082f6202/data/train-%05d-of-00431.parquet'
CLOTH = {  # name: file, row, SHA-256 of the colour and of the height
    'acg_fabric_069': (327, 8, 'f0e23c06ff9d31bed51c52d4f7b51c1377514bd2f9f488e5a8ff14bec80e42cd', '82df5f19e3aff9e547c9e42fe54b1e6fbf20a949294e84a59b14240681feb8f4'),
    'acg_fabric_077': (119, 5, '8e03ec276a342c2c2afb85227138b8a4ec278880cdd17d81979b83fc3c580e66', '1d2effece003ee98c9657985a616bd45ed1afa230b0b2d45f36e1caae4c14f79'),
    'st_fabric_104': (118, 0, 'a56993fe1138dca5f4d0be83b888304dce7e02234bf307b0f40894417b44ff81', 'd0b4f8fd2715b132b180cf7996c99044d87e17381da3bbd41502fc8f183fc311'),
    'acg_fabric_070': (26, 12, '095fc8402c09fa1db5cdb0ded4a716dedd256da9eee7130e1d61c1c7bfe1eb7d', '17736fa047895454828ea2686d34324c6ca3e1d7dc810958a955e208a41a84a3')}


class Remote(io.RawIOBase):
    """A file on the network of which only the asked bytes are fetched."""
    def __init__(s, url): s.url, s.at, s.web = url, 0, requests.Session(); s.size = int(s.get(0, 0).headers['Content-Range'].split('/')[1])
    def get(s, a, b): r = s.web.get(s.url, headers={'Range': f'bytes={a}-{b}'}, timeout=120); r.raise_for_status(); assert r.status_code == 206, 'the server sends whole files only'; return r
    def seekable(s): return True
    def readable(s): return True
    def tell(s): return s.at
    def seek(s, to, how=0): s.at = to+(0, s.at, s.size)[how]; return s.at
    def read(s, n=-1):
        n = s.size-s.at if n is None or n < 0 else min(n, s.size-s.at)
        if n <= 0: return b''
        out = s.get(s.at, s.at+n-1).content; s.at += len(out); return out
    def readinto(s, b): d = s.read(len(b)); b[:len(d)] = d; return len(d)


if __name__ == '__main__':
    os.makedirs(ROOT, exist_ok=True)
    for name, (file, row, *want) in CLOTH.items():
        for kind, sha in zip(('basecolor', 'height'), want):
            path = ROOT+f'{name}_{kind}.png'
            if not os.path.exists(path):
                for i, b in enumerate(pq.ParquetFile(Remote(FROM % file), buffer_size=16 << 20, pre_buffer=False).iter_batches(batch_size=1, columns=[kind], use_threads=False)):
                    if i == row: open(path, 'wb').write(b.column(0)[0].as_py()['bytes']); break
            assert hashlib.sha256(open(path, 'rb').read()).hexdigest() == sha, path+' is not the picture this was made for'; print(name, kind)
