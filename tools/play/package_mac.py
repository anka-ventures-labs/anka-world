"""Make a signed Mac app from a built project, and refuse one that would lack its files.

    GODOT=... python3 package_mac.py PROJECT OUT --version 0.1.0 [--template macos.zip]

PROJECT needs a macOS preset in export_presets.cfg. OUT must be new or empty. The app is signed
ad hoc: it opens on your own Macs, and elsewhere only after right click, Open. NOTICES.txt lies
beside it, in the archive too: everybody's credits and licences, for a player to read. Test the app that
comes out, not the project: a file that the preset leaves out is missing only here.
"""
import argparse
import hashlib
import os
import re
import shutil
import subprocess
import sys
from fnmatch import fnmatch
from pathlib import Path

HERE = Path(__file__).resolve().parent
# What Godot packs by itself, and what never belongs in an app.
OWN = {".gd", ".json", ".tscn", ".tres", ".gdshader", ".gdshaderinc", ".gdextension", ".import", ".uid", ".cfg", ".godot"}
QUIET = {".md", ".DS_Store", ".gitignore", ".gdignore"}


def left_out(project, preset):
    # Data files that neither Godot's import nor the preset's filter takes along.
    found = re.search(r'^include_filter="(.*)"$', preset, re.M)
    filters = [f.strip() for f in (found.group(1) if found else "").split(",") if f.strip()]
    lost = []
    for path in sorted(project.rglob("*")):
        name = path.relative_to(project).as_posix()
        if not path.is_file() or name.startswith((".godot/", "tests/")): continue
        # Licences ask that the credits come along.
        if path.suffix in OWN | QUIET and path.name != "CREDITS.md" or path.name in QUIET or path.name == "LICENSE": continue
        if path.with_name(path.name + ".import").exists(): continue
        # Godot's star also crosses folders.
        if not any(fnmatch(name, f) for f in filters): lost.append(name)
    return lost


def notices(project):
    """Whose work is in the game: the place's own list of sources beside the project, then each credit and licence inside it."""
    found = [p for p in sorted(project.rglob("*")) if p.is_file() and p.stem.upper() in ("CREDITS", "LICENSE", "LICENCE", "NOTICES", "NOTICE")
             and p.suffix in ("", ".md", ".txt") and not p.relative_to(project).as_posix().startswith((".godot/", "tests/"))]
    if (project.parent / "CREDITS.md").is_file(): found.insert(0, project.parent / "CREDITS.md")
    parts = [f"==== {p.relative_to(project.parent).as_posix()}\n\n{p.read_text().strip()}\n" for p in found]
    return "\n\n".join(parts)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("project", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--version", required=True)
    parser.add_argument("--template", type=Path)
    args = parser.parse_args()
    if not re.fullmatch(r"\d+(\.\d+){1,2}", args.version): parser.error("Use a version such as 0.1.0")
    out = args.out.resolve()
    if out.exists() and any(out.iterdir()): parser.error(f"{out} is not empty")
    out.mkdir(parents=True, exist_ok=True)
    godot = os.environ.get("GODOT", "godot")
    copy = out / "project"
    subprocess.run(["cp", "-Rc" if sys.platform == "darwin" else "-R", str(args.project.resolve()), str(copy)], check=True)
    preset = (copy / "export_presets.cfg").read_text()
    preset = re.sub(r'(application/short_version)=".*"', rf'\1="{args.version}"', preset)
    if args.template:
        preset = re.sub(r'(custom_template/release)=".*"', lambda m: f'{m[1]}="{args.template.resolve()}"', preset)
    (copy / "export_presets.cfg").write_text(preset)

    def run(*words, seconds=600):
        done = subprocess.run([godot, "--headless", "--path", str(copy), *words], capture_output=True, text=True,
                              errors="replace", timeout=seconds)
        text = done.stdout + done.stderr
        if done.returncode or "ERROR:" in text: sys.exit(text[-4000:])
        return text
    if "Mac display OK" not in run("--quit-after", "2", "--script", str(HERE / "mac_display.gd"), seconds=60): sys.exit("Display check did not run")
    run("--import")
    lost = left_out(copy, preset)
    if lost: sys.exit("Not in the app, add them to include_filter: " + ", ".join(lost[:12]))
    archive, notice = out / "app.zip", out / "NOTICES.txt"
    if "Godot notice OK" not in run("--script", str(HERE / "godot_notice.gd"), "--", str(notice), seconds=60): sys.exit("No notice of Godot's")
    notice.write_text(notices(args.project.resolve()) + "\n\n" + notice.read_text())
    run("--export-release", "macOS", str(archive))
    # Nobody can open what is packed inside the app.
    subprocess.run(["zip", "-jq", str(archive), str(notice)], check=True)
    subprocess.run(["ditto", "-x", "-k", str(archive), str(out)], check=True)
    apps = list(out.glob("*.app"))
    if len(apps) != 1: sys.exit("Export made no app")
    subprocess.run(["codesign", "--verify", "--deep", "--strict", str(apps[0])], check=True)
    shutil.rmtree(copy)
    print(apps[0])
    print("sha256", hashlib.sha256(archive.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
