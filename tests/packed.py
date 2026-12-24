"""tools/play/packed.py on an invented place: never packed, packed, a scan changed, somebody new, a file gone."""
import hashlib
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tools.play.packed import told

with tempfile.TemporaryDirectory() as where:
    game = Path(where)
    files = {"assets/people/cast/ann.page.bin": b"ann", "assets/finish/common/road.scan.bin": b"road"}
    for name, said in files.items():
        (game / name).parent.mkdir(parents=True, exist_ok=True)
        (game / name).write_bytes(said)
    assert "not packed" in told(game)
    (game / "data/pictures").mkdir(parents=True)
    (game / "data/pictures/packed.json").write_text(json.dumps({"from": {"res://" + k: hashlib.md5(v).hexdigest() for k, v in files.items()}}))
    assert told(game) is None
    (game / "assets/finish/common/road.scan.bin").write_bytes(b"another road")
    assert "road.scan.bin has changed" in told(game)
    (game / "assets/finish/common/road.scan.bin").write_bytes(b"road")
    (game / "assets/people/cast/bob.page.bin").write_bytes(b"bob")
    assert "bob.page.bin is new" in told(game)
    (game / "assets/people/cast/bob.page.bin").write_bytes(b"ann")
    assert told(game) is None, "the same picture under another name"
    (game / "assets/people/cast/bob.page.bin").unlink()
    (game / "assets/people/cast/ann.page.bin").unlink()
    assert "ann.page.bin is gone" in told(game)
print("PASS packed pictures: never, still, changed, new and gone")
