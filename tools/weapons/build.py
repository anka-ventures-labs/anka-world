"""Builds weapons from their recipes: fetches each source once, checks it, and dresses it.

    python3 tools/weapons/build.py WORK OUT              every recipe
    python3 tools/weapons/build.py WORK OUT ak dao       only these

WORK keeps the sources, OUT gets NAME.gltf with its .bin and pictures. Four at a time; the whole roster takes a few minutes.
Needs numpy, scipy, Pillow, and meshoptimizer for a few. ROSTER.md says whom to credit for each."""
import hashlib
import http.client
import json
import subprocess
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent


def right(path, source):
    return path.exists() and hashlib.sha256(path.read_bytes()).hexdigest() == source["sha256"]


def fetched(source, work, wait=2):
    """The source, whole and the very one, or a path where there is nothing."""
    path = work / source["file"].split("/")[-1]
    for attempt in range(4):
        if right(path, source):
            return path
        path.unlink(missing_ok=True)  # cut short, or another file
        try:
            request = urllib.request.Request(source["file"], headers={"User-Agent": "asset-survey/1.0"})
            path.write_bytes(urllib.request.urlopen(request, timeout=300).read())
        except (OSError, http.client.HTTPException):
            time.sleep(wait << attempt)
    if not right(path, source):
        path.unlink(missing_ok=True)
    return path


def build(plan, work, out):
    source = json.loads(plan.read_text())["source"]
    made = source.get("made")  # nothing to fetch
    source = "-" if made else fetched(source, work)
    if not made and not source.exists():
        return f"FAULT {plan.stem}: its source could not be fetched whole. Is {source.name} still what the recipe was written for?"
    done = subprocess.run([sys.executable, HERE / "dress.py", plan, source, out / f"{plan.stem}.gltf"], capture_output=True, text=True)
    lines = (done.stdout if done.returncode == 0 else done.stderr).strip().splitlines()
    return ("" if done.returncode == 0 else f"FAULT {plan.stem}: ") + (lines[-1] if lines else "nothing was said")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    work, out = Path(sys.argv[1]), Path(sys.argv[2])
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    plans = sorted((HERE / "recipes").glob("*.json"))
    if sys.argv[3:]:
        plans = [HERE / "recipes" / f"{name}.json" for name in sys.argv[3:]]
        unknown = [plan.stem for plan in plans if not plan.exists()]
        if unknown:
            sys.exit(f"No recipe for {', '.join(unknown)}. ROSTER.md has the names.")
    fetchers = {}  # recipes that share a source must not fetch it twice at once
    for plan in plans:
        source = json.loads(plan.read_text())["source"]
        if not source.get("made"):
            fetchers.setdefault(source["file"], source)
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda s: fetched(s, work), fetchers.values()))
        said = list(pool.map(lambda p: build(p, work, out), plans))
    print("\n".join(said))
    sys.exit(any(line.startswith("FAULT") for line in said))
