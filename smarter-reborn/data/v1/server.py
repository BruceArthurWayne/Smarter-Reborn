"""Read-only simulator with fixed resources and no vendor or broker connections."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from time import monotonic
from models import snapshot

START = monotonic()
PAGE = Path(__file__).with_name("index.html").read_bytes()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # Never log request paths, headers or cookies.

    def do_GET(self):
        path = self.path.partition("?")[0]
        mime = "application/json"
        if path == "/":
            body = PAGE
            mime = "text/html; charset=utf-8"
        elif path == "/api/state":
            body = snapshot(int((monotonic() - START) // 15)).encode()
        elif path == "/health":
            body = b'{"ok":true}'
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy",
                         "default-src 'none'; style-src 'unsafe-inline'; "
                         "script-src 'unsafe-inline'; connect-src 'self'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
