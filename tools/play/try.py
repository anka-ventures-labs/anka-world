"""Everything between a clone of a place and somebody who plays it: fetch, make, make again after a pull, play, measure, take pictures, show it in a browser.

    sh tools/try.sh                    plays it at the usual quality. `full`, `middle`, `cheap` or whatever try.json calls them are the others
    sh tools/try.sh numbers [LEVEL]    how fast each view of data/drive.json is on this computer, into numbers.txt
    sh tools/try.sh pictures           the same views as pictures, 1920 x 1080, into pictures/
    sh tools/try.sh browser [NAME]     plays it here and shows it in a browser elsewhere, on a private network of your own. Ctrl+C ends it
    sh tools/try.sh build              only makes it ready
    sh tools/try.sh update             fetches what is new and makes it ready. Stops and names them if there are changes of your own, and never throws one away

`tools/try.sh` in the place finds a Python and starts this one. `try.json` beside atum.lock.json says what is different here. All of it may be left out:

    {"name": "Our town",
     "levels": {"full": [], "middle": ["--middle"], "cheap": ["--cheap"]}, "level": "middle",
     "build": {"run": "tools/all.sh", "makes": "game/data/finish/finish.json", "from": ["sources", "tools", "game/data", "game/assets"],
               "clean": ["game/assets", "game/data"], "needs": ["node"], "python": ["numpy==2.5.5"], "pythons": ["3.12", "3.14"], "minutes": 10},
     "browser": {"port": 8010, "https": 8450, "share": 75, "idle": 90, "touch": "E:Use,Space:Jump"}}

`run` gets PYTHON with the packages of `python`, GODOT, and ENGINE, a clone of Atum World that has the pinned commit, for `engine.py fill`. It is fetched into build/, with no
files laid out, unless ENGINE names one. `makes` is a file that is there
afterwards. When Git has something new in `from`, in the pin or in try.json, whatever Git ignores in `clean` is thrown away and made again: an old piece beside a new one is worse than waiting.
Best is a build that writes nothing Git holds. If yours does, build/left says what it changed, and `update` puts exactly that back, as long as nobody has touched it since.
That happens only where this script fetched the engine itself. Any other folder is somebody's workshop and is left as it is.
"""
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
GODOT = "4.7"
LEVELS = {"full": [], "middle": ["--middle"], "cheap": ["--cheap"]}
MAC = platform.system() == "Darwin"


class Missing(Exception):
    pass


def get(what, mac, other=""):
    """How somebody comes by a program."""
    return f"{what} is missing: " + (f"brew install {mac}" if MAC else other or f"install {mac}")


def godot():
    at = os.environ.get("GODOT") or shutil.which("godot") or "/Applications/Godot.app/Contents/MacOS/Godot"
    if not shutil.which(at): raise Missing(get(f"Godot {GODOT}", "--cask godot", "https://godotengine.org, and say GODOT=/where/it/is"))
    said = subprocess.run([at, "--version"], capture_output=True, text=True).stdout.strip()
    if not said.startswith(GODOT + "."): raise Missing(f"This place wants Godot {GODOT}, and here is {said or 'something else'}: {at}")
    return shutil.which(at)


def python(pythons):
    """One that has the packages of the tools ready made. The one that runs this may be older."""
    low, high = (tuple(map(int, v.split("."))) for v in pythons)
    for one in filter(None, [os.environ.get("PYTHON"), sys.executable, *(f"python3.{n}" for n in range(high[1], low[1] - 1, -1))]):
        if not shutil.which(one): continue
        said = subprocess.run([one, "-c", "import sys; print(*sys.version_info[:2])"], capture_output=True, text=True).stdout.split()
        if len(said) == 2 and low <= tuple(map(int, said)) <= high: return shutil.which(one)
    raise Missing(get(f"Python {pythons[0]} to {pythons[1]}", f"python@{pythons[1]}"))


def git(place, *words): return subprocess.run(["git", "-C", str(place), *words], capture_output=True, text=True)


class Place:
    def __init__(self, folder):
        self.at = Path(folder).resolve()
        file = self.at / "try.json"
        self.how = json.loads(file.read_text()) if file.exists() else {}
        self.build = self.how.get("build")
        self.work = self.at / "build"
        self.levels = self.how.get("levels", LEVELS)
        self.level = self.how.get("level", next(iter(self.levels)))
        if self.level not in self.levels: raise Missing(f"try.json: `level` is {self.level}, and `levels` has {', '.join(self.levels)}")

    def state(self):
        """What the place is made from, as Git has it. Nothing outside Git."""
        said = git(self.at, "ls-tree", "-r", "HEAD", "--", "atum.lock.json", "try.json", *self.build.get("from", []))
        return hashlib.sha256(said.stdout.encode()).hexdigest() if said.returncode == 0 and said.stdout else None

    def old(self):
        made = self.work / "made"
        return (self.work / "atum-world").is_dir() and self.state() is not None and (made.read_text().strip() if made.exists() else None) != self.state()

    def changed(self):
        """What Git holds and finds changed, in the whole clone: {name from its top: hash of what lies there, or "" for nothing}, and whether something is laid out for a commit already."""
        said = git(self.at, "status", "--porcelain", "-z", "--untracked-files=no", "--ignore-submodules")
        top = Path(git(self.at, "rev-parse", "--show-toplevel").stdout.strip() or self.at)
        # Two letters, a space and the name. After a renamed one its old name follows, but that is laid out and ends the matter.
        rows = [r for r in said.stdout.split("\0") if r] if said.returncode == 0 else []
        staged = any(r[0] not in " ?" for r in rows)
        print_ = lambda p: hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() and not p.is_symlink() else ""
        return {r[3:]: print_(top / r[3:]) for r in rows if len(r) > 3}, staged, top

    def left(self):
        file = self.work / "left"
        return json.loads(file.read_text()) if file.exists() else {}

    def update(self):
        now, staged, top = self.changed()
        left = self.left()
        own = sorted(k for k, v in now.items() if staged or left.get(k) != v)
        if own:
            raise Missing("Nothing was updated. These files are not as the last commit has them, and the build did not write them so:\n  " + "\n  ".join(own[:20]) + (f"\n  and {len(own) - 20} more" if len(own) > 20 else "")
                          + "\nKeep what is yours, with git commit or git stash. What is not: git checkout -- FILE. Then ask again")
        was = git(self.at, "rev-parse", "HEAD").stdout
        if now:
            print(f"Putting back {len(now)} files that only the build had changed", flush=True)
            subprocess.run(["git", "-C", str(top), "checkout", "-q", "--", *sorted(now)], check=True)
            (self.work / "left").unlink()
        done = git(self.at, "pull", "-q", "--ff-only")
        if done.returncode: raise Missing("Git could not fetch what is new, and nothing was thrown away:\n" + done.stderr.strip())
        print("There was nothing new" if git(self.at, "rev-parse", "HEAD").stdout == was else "Fetched what is new", flush=True)

    def engine(self):
        if os.environ.get("ENGINE"): return os.environ["ENGINE"]
        clone, lock = self.work / "atum-world", json.loads((self.at / "atum.lock.json").read_text())
        pin = lock["commit"]
        if not (clone / ".git").is_dir():
            subprocess.run(["git", "init", "-q", str(clone)], check=True)
            subprocess.run(["git", "-C", str(clone), "remote", "add", "origin", lock["repository"]], check=True)
        if git(clone, "cat-file", "-e", pin + "^{commit}").returncode:
            print("Fetching Atum World", pin, flush=True)
            subprocess.run(["git", "-C", str(clone), "fetch", "-q", "--depth", "1", "origin", pin], check=True)
        return str(clone)

    def tools(self):
        """A Python with what the tools need, in a folder of its own."""
        wanted = self.build.get("python", [])
        base = python(self.build.get("pythons", ["3.12", "3.14"])) if wanted else sys.executable
        if not wanted: return base
        venv, ready = self.work / "venv", self.work / "venv/ready"
        if not ready.exists() or ready.read_text() != "\n".join(wanted):
            print("Fetching what the tools need", flush=True)
            shutil.rmtree(venv, ignore_errors=True)
            subprocess.run([base, "-m", "venv", str(venv)], check=True)
            # Only what comes ready made: nobody who wants to play has a compiler.
            subprocess.run([str(venv / "bin/pip"), "install", "-q", "--disable-pip-version-check", "--only-binary=:all:", *wanted], check=True)
            ready.write_text("\n".join(wanted))
        return str(venv / "bin/python")

    def make(self, engine_program):
        if not self.build: return
        makes, old = self.at / self.build["makes"], self.old()
        if makes.exists() and not old: return
        for one in self.build.get("needs", []):
            if not shutil.which(one): raise Missing(get(one, one))
        env = {**os.environ, "GODOT": engine_program, "PYTHON": self.tools(), "ENGINE": self.engine()}
        if old:
            if makes.exists(): print("There is something new: making the place again")
            if self.build.get("clean"): subprocess.run(["git", "-C", str(self.at), "clean", "-fdXq", "--", *self.build["clean"]], check=True)
            shutil.rmtree(self.at / "game/.godot", ignore_errors=True)
        print(f"Making the place, once, about {self.build.get('minutes', 5)} minutes", flush=True)
        # What somebody has changed before is his own, whatever the build then does to it.
        left, before = self.left(), self.changed()[0]
        own = {k for k, v in before.items() if left.get(k) != v}
        self.work.mkdir(exist_ok=True)
        try: subprocess.run(["sh", self.build["run"]], cwd=self.at, env=env, check=True)
        finally: (self.work / "left").write_text(json.dumps({k: v for k, v in self.changed()[0].items() if k not in own}, indent=1) + "\n")
        if not makes.exists(): raise Missing(f"{self.build['run']} ended well and did not make {self.build['makes']}")
        self.work.mkdir(exist_ok=True)
        (self.work / "made").write_text((self.state() or "") + "\n")

    def ready(self, program):
        self.make(program)
        game = str(self.at / "game")
        # Godot leaves with an error after a first import that went well.
        if not (self.at / "game/.godot").is_dir(): subprocess.run([program, "--headless", "--path", game, "--import"], capture_output=True)
        if subprocess.run([sys.executable, str(HERE / "packed.py"), game], stdout=subprocess.DEVNULL).returncode:
            print("Packing the pictures for the graphics card. The first time takes minutes", flush=True)
            subprocess.run([program, "--headless", "--path", game, "--script", str(HERE / "pack.gd")], check=True)

    def browser(self, program, name):
        for one in ("node", "ffmpeg"):
            if not shutil.which(one): raise Missing(get(one, one))
        how = self.how.get("browser", {})
        port, https = int(os.environ.get("PORT", how.get("port", 8010))), how.get("https", 8450)
        if not name:
            net = shutil.which("tailscale") or "/Applications/Tailscale.app/Contents/MacOS/Tailscale"
            try: name = json.loads(subprocess.run([net, "status", "--json"], capture_output=True, text=True).stdout)["Self"]["DNSName"].rstrip(".")
            except (OSError, ValueError, KeyError, TypeError): name = ""
        print(f"On this computer: http://localhost:{port}")
        if name:
            print(f"On your other devices: https://{name}:{https}\nOnce, in another window, so that they get there: tailscale serve --bg --https={https} http://127.0.0.1:{port}")
        else: print("For other devices this computer has to be on Tailscale")
        print("There is no password. Never put it on the open internet", flush=True)
        words = ["node", str(HERE / "stream/serve.mjs"), str(self.at / "game"), "--port", str(port), "--name", self.how.get("name", self.at.name), "--share", str(how.get("share", 75)), "--idle", str(how.get("idle", 90)),
                 "--home", str(self.work / "browser")]
        if name: words += ["--host", name]
        if how.get("touch"): words += ["--touch", how["touch"]]
        os.environ["GODOT"] = program
        return [*words, "--", *self.levels[self.level]]


def main(folder, words):
    place = Place(folder)
    word, rest = (words[0] if words else place.level), words[1:]
    if word in ("-h", "--help") or word not in (*place.levels, "numbers", "pictures", "browser", "build", "update") or len(rest) > (word in ("numbers", "browser")):
        raise SystemExit(__doc__)
    level = rest[0] if word == "numbers" and rest else place.level
    if level not in place.levels: raise Missing(f"No quality called {level}. There are: {', '.join(place.levels)}")
    if word == "update":
        place.update()
        # What was fetched may have another try.py.
        os.execvp("sh", ["sh", str(place.at / "tools/try.sh"), "build"])
    program = godot()
    place.ready(program)
    game = [program, "--path", str(place.at / "game")]
    if word == "build": return
    if word == "numbers": run = [*game, "--resolution", "1920x1080", "--script", str(HERE / "numbers.gd"), "--", "--level", level, *place.levels[level]]
    elif word == "pictures":
        (place.at / "pictures").mkdir(exist_ok=True)
        run = [*game, "--resolution", "1920x1080", "--", "--views", "res://data/drive.json", "--capture", str(place.at / "pictures"), "--size", "1920x1080"]
    elif word == "browser": run = place.browser(program, rest[0] if rest else "")
    else: run = [*game, "--", *place.levels[word]] if place.levels[word] else game
    sys.stdout.flush()
    os.chdir(place.at)
    os.execvp(run[0], run)


if __name__ == "__main__":
    try: main(os.environ.get("PLACE", "."), sys.argv[1:])
    except Missing as wrong: raise SystemExit(str(wrong))
    except subprocess.CalledProcessError as wrong: raise SystemExit(f"This did not work: {' '.join(map(str, wrong.cmd))}")
