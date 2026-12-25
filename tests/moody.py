"""A server of files that breaks off its answers now and then, as public archives do: python3 tests/moody.py FOLDER [NAME=TIMES ...]

The first TIMES reads of NAME end after ten bytes. Prints its port, and serves until its input ends. A process of its own: GDAL holds Python's lock while it waits.
"""
import http.server
import sys
import threading
from pathlib import Path

folder = Path(sys.argv[1])
drops = {k: int(v) for k, v in (a.split("=") for a in sys.argv[2:])}


class Moody(http.server.BaseHTTPRequestHandler):
    def log_message(self, *_): pass

    def do_HEAD(self): self.do_GET()

    def do_GET(self):
        name = self.path.split("?")[0][1:]
        if not (folder / name).is_file(): return self.send_error(404)
        data = (folder / name).read_bytes()
        first, last, asked = 0, len(data) - 1, self.headers.get("Range")
        if asked:
            a, b = asked.split("=")[1].split("-")
            first, last = int(a), min(int(b or last), last)
        self.send_response(206 if asked else 200)
        if asked: self.send_header("Content-Range", f"bytes {first}-{last}/{len(data)}")
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(last + 1 - first))
        self.end_headers()
        if self.command == "HEAD": return
        if drops.get(name, 0) > 0:
            drops[name] -= 1
            self.wfile.write(data[first:first + 10])
        else: self.wfile.write(data[first:last + 1])


server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Moody)
threading.Thread(target=server.serve_forever, daemon=True).start()
print(server.server_port, flush=True)
sys.stdin.read()
