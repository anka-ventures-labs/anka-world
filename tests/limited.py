"""Runs a program, and ends it if it hangs: python3 tests/limited.py SECONDS PROGRAM ...

A test that waits for ever says nothing until the build runs out of time, and not even which test it was. This one is told to abort, on which Godot prints
where it was, and counts as failed.
"""

import signal
import subprocess
import sys

run = subprocess.Popen(sys.argv[2:])
for name in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP): signal.signal(name, lambda which, _: run.send_signal(which))
try:
    code = run.wait(float(sys.argv[1]))
except subprocess.TimeoutExpired:
    print(f"ERROR: hangs after {sys.argv[1]} s: {' '.join(sys.argv[2:])}", file=sys.stderr, flush=True)
    run.send_signal(signal.SIGABRT)
    try: run.wait(10)
    except subprocess.TimeoutExpired: run.kill()
    code = 1
sys.exit(code if code >= 0 else 128 - code)
