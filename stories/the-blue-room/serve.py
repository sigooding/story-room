"""Static server for THE BLUE ROOM, with byte ranges.

python -m http.server answers 200 to a Range request, which stops a browser
seeking inside an audio file. This serves 206 with Content-Range so the tape
can be scrubbed, and it sets the MIME types the page needs.

    python3 serve.py            # http://0.0.0.0:8010
    python3 serve.py 9000       # a different port

Nothing here reaches the network. It serves ./web.
"""

import os
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")
TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".mp3": "audio/mpeg",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".svg": "image/svg+xml",
    ".woff2": "font/woff2",
    ".md": "text/plain; charset=utf-8",
    ".json": "application/json",
}
RANGE = re.compile(r"bytes=(\d*)-(\d*)")


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        sys.stderr.write("%s %s\n" % (self.address_string(), fmt % args))

    def guess(self, path):
        return TYPES.get(os.path.splitext(path)[1].lower(), "application/octet-stream")

    def resolve(self):
        rel = self.path.split("?", 1)[0].lstrip("/")
        if rel in ("", "index"):
            rel = "index.html"
        full = os.path.normpath(os.path.join(ROOT, rel))
        if not full.startswith(ROOT) or not os.path.isfile(full):
            return None
        return full

    def send_head(self, body=True):
        full = self.resolve()
        if full is None:
            self.send_error(404, "not found")
            return None
        size = os.path.getsize(full)
        ctype = self.guess(full)
        rng = RANGE.match(self.headers.get("Range", "") or "")
        start, end = 0, size - 1
        partial = False
        if rng:
            a, b = rng.group(1), rng.group(2)
            if a:
                start = int(a)
                end = int(b) if b else size - 1
            elif b:  # suffix range
                start = max(0, size - int(b))
            start = min(start, size - 1)
            end = min(end, size - 1)
            partial = True

        self.send_response(206 if partial else 200)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(end - start + 1))
        if partial:
            self.send_header("Content-Range", "bytes %d-%d/%d" % (start, end, size))
        self.send_header("Cache-Control", "public, max-age=3600")
        self.end_headers()

        if not body:
            return None
        with open(full, "rb") as fh:
            fh.seek(start)
            return fh.read(end - start + 1)

    def do_HEAD(self):
        self.send_head(body=False)

    def do_GET(self):
        data = self.send_head(body=True)
        if data is not None:
            self.wfile.write(data)


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8010
    server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    sys.stderr.write("THE BLUE ROOM  ->  http://0.0.0.0:%d  (serving %s)\n" % (port, ROOT))
    sys.stderr.flush()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")


if __name__ == "__main__":
    main()
