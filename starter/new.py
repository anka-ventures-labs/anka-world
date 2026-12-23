"""Start a new place on Atum World.

    git -C ENGINE fetch origin
    python3 ENGINE/starter/new.py "Name of the place" FOLDER [--branch BRANCH]

Writes a small game that already runs, walks, can be photographed and tested, and pins the
engine's newest commit on main in it. FOLDER must be new or empty. --branch pins an open branch.
"""
import argparse
import re
import shutil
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
    args = parser.parse_args()
    folder = args.folder.resolve()
    if folder.exists() and any(folder.iterdir()): parser.error(f"{folder} is not empty")
    if '"' in args.name or "\\" in args.name: parser.error("Leave quotes and backslashes out of the name")
    plain = unicodedata.normalize("NFKD", args.name.replace("đ", "d").replace("Đ", "D")).encode("ascii", "ignore").decode()
    slug = re.sub("[^a-z0-9]+", "-", plain.lower()).strip("-")
    if not slug: parser.error("The name needs a Latin letter or a digit")
    shutil.copytree(HERE / "place", folder, dirs_exist_ok=True)
    (folder / "gitignore").rename(folder / ".gitignore")
    shutil.copy(HERE.parent / "tools/play/engine.py", folder / "engine.py")
    for path in folder.rglob("*"):
        if path.is_file():
            path.write_text(path.read_text().replace("__NAME__", args.name).replace("__SLUG__", slug))
    head = subprocess.run(["git", "-C", str(HERE.parent), "rev-parse", "refs/remotes/origin/" + args.branch],
                          check=True, capture_output=True, text=True).stdout.strip()
    subprocess.run([sys.executable, str(folder / "engine.py"), "candidate", str(HERE.parent), head, args.branch], check=True)
    print(f"{folder}\nNext: read AGENTS.md there, then fill data/place.json from real sources.")


if __name__ == "__main__":
    main()
