"""Tiny range-capable static server for the THE WAR OF THE WORLDS preview reel.

python -m http.server answers 200 to Range requests, which stops browsers from
seeking inside the film. This adds byte ranges, correct MIME types and HEAD.
"""
import os
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.abspath(__file__))
TYPES = {
    ".html": "text/html; charset=utf-8",
    ".mp4": "video/mp4",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".mp3": "audio/mpeg",
    ".md": "text/plain; charset=utf-8",
    ".txt": "text/plain; charset=utf-8",
}
RANGE = re.compile(r"bytes=(\d*)-(\d*)")


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        sys.stderr.write("%s %s\n" % (self.address_string(), fmt % args))

    def resolve(self):
        path = self.path.split("?", 1)[0].split("#", 1)[0]
        if path in ("", "/"):
            path = "/index.html"
        path = os.path.normpath(os.path.join(ROOT, path.lstrip("/")))
        # only the reel's own furniture is public: the page, the cut, the stills
        allowed = (os.path.join(ROOT, "release"), os.path.join(ROOT, "art"))
        if path != os.path.join(ROOT, "index.html") and not path.startswith(allowed):
            return None
        if os.path.isdir(path):
            path = os.path.join(path, "index.html")
        return path if os.path.isfile(path) else None

    def send_head(self, body):
        path = self.resolve()
        if path is None:
            self.send_error(404, "not here")
            return
        size = os.path.getsize(path)
        ctype = TYPES.get(os.path.splitext(path)[1].lower(), "application/octet-stream")
        start, end, partial = 0, size - 1, False

        header = self.headers.get("Range")
        if header:
            m = RANGE.match(header.strip())
            if m:
                lo, hi = m.group(1), m.group(2)
                if lo:
                    start = int(lo)
                    if hi:
                        end = min(int(hi), size - 1)
                elif hi:  # suffix range: last N bytes
                    start = max(size - int(hi), 0)
                if start > end or start >= size:
                    self.send_response(416)
                    self.send_header("Content-Range", "bytes */%d" % size)
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                partial = True

        length = end - start + 1
        self.send_response(206 if partial else 200)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(length))
        self.send_header("Cache-Control", "no-cache")
        if partial:
            self.send_header("Content-Range", "bytes %d-%d/%d" % (start, end, size))
        self.end_headers()

        if body:
            with open(path, "rb") as fh:
                fh.seek(start)
                remaining = length
                while remaining > 0:
                    chunk = fh.read(min(256 * 1024, remaining))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    remaining -= len(chunk)

    def do_GET(self):
        self.send_head(True)

    def do_HEAD(self):
        self.send_head(False)


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    srv = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    sys.stderr.write("THE WAR OF THE WORLDS reel on http://0.0.0.0:%d\n" % port)
    srv.serve_forever()
