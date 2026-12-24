"""Start a new place on Atum World.

    git -C ENGINE fetch origin
    python3 ENGINE/starter/new.py "Name of the place" FOLDER [--finish PACK] [--branch BRANCH]

Writes a small game that already runs, walks, can be photographed and tested, and pins the
engine's newest commit on main in it. FOLDER must be new or empty. --branch pins an open branch.
PACK is how the streets look until you have measured them: tropical_city, dry_coast or temperate_brick. Without
it all three come along and the latitude of the town chooses.
"""
import argparse
import json
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("name")
    parser.add_argument("folder", type=Path)
    parser.add_argument("--branch", default="main")
    parser.add_argument("--finish")
    args = parser.parse_args()
    folder = args.folder.resolve()
    if folder.exists() and any(folder.iterdir()): parser.error(f"{folder} is not empty")
    if '"' in args.name or "\\" in args.name: parser.error("Leave quotes and backslashes out of the name")
    plain = unicodedata.normalize("NFKD", args.name.replace("đ", "d").replace("Đ", "D")).encode("ascii", "ignore").decode()
    slug = re.sub("[^a-z0-9]+", "-", plain.lower()).strip("-")
    if not slug: parser.error("The name needs a Latin letter or a digit")
    def git(*words): return subprocess.run(["git", "-C", str(HERE.parent), *words], check=True, capture_output=True).stdout
    head = git("rev-parse", "refs/remotes/origin/" + args.branch).decode().strip()
    # Everything from the commit that is pinned. The clone may stand at another one.
    top = "starter/place/"
    names = [n for n in git("ls-tree", "-rz", "--name-only", head, "--", top).decode().split("\0") if n]
    if not names: parser.error(f"{args.branch} has no starter")
    for name, to in [(n, n[len(top):]) for n in names] + [("tools/play/engine.py", "engine.py")]:
        to = folder / (".gitignore" if to == "gitignore" else to)
        to.parent.mkdir(parents=True, exist_ok=True)
        to.write_bytes(git("cat-file", "blob", f"{head}:{name}"))
    for path in folder.rglob("*"):
        if path.is_file():
            path.write_text(path.read_text().replace("__NAME__", args.name).replace("__SLUG__", slug))
    subprocess.run([sys.executable, str(folder / "engine.py"), "candidate", str(HERE.parent), head, args.branch], check=True)
    # What a town is dressed in: scans, plants and cloud.
    packs = sorted({n.split("/")[2] for n in git("ls-tree", "-r", "--name-only", head, "--", "assets/finish/").decode().split()} - {"common"})
    if args.finish and args.finish not in packs: parser.error(f"No finish called {args.finish}. There are: {', '.join(packs)}")
    if packs:
        said = folder / "game/data/place.json"
        if args.finish: said.write_text(said.read_text().replace('"pack": "by latitude"', f'"pack": "{args.finish}"'))
        # And who is in its streets, as each pack says.
        who = [a for p in packs if args.finish in (None, p) for a in json.loads(git("show", f"{head}:addons/anka_world/finish/packs/{p}.json"))["life"]["assets"]]
        wanted = [*dict.fromkeys(who), "assets/finish/common", *[f"assets/finish/{p}" for p in packs if args.finish in (None, p)], "assets/skies/decks"]
        subprocess.run([sys.executable, str(folder / "engine.py"), "add", str(HERE.parent), *wanted], check=True)
    print(f"{folder}\nNext: read AGENTS.md there, then fill data/place.json from real sources.")


if __name__ == "__main__":
    main()
