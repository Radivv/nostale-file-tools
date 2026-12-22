"""A folder shown to a phone in the same home network, read only, behind an address nobody can guess. Written from scratch."""
from __future__ import annotations

import http.server
import posixpath
import secrets
import socket
import threading
import urllib.parse


def address() -> str:
    """The address of this computer in the home network ("127.0.0.1" without one). Nothing is sent."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("192.0.2.1", 9))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


class Show:
    def __init__(self, folder: str, host: str | None = None) -> None:
        self.key = key = secrets.token_urlsafe(6)
        self.host = host or address()
        self.seen = 0
        me = self

        class Handler(http.server.SimpleHTTPRequestHandler):
            def __init__(self, *a, **k):
                super().__init__(*a, directory=folder, **k)

            def send_head(self):
                path = urllib.parse.unquote(urllib.parse.urlsplit(self.path).path)
                if not path.startswith(f"/{key}/") or ".." in posixpath.normpath(path):
                    self.send_error(404)
                    return None
                me.seen += path == f"/{key}/"
                self.path = self.path[len(key) + 1:]
                return super().send_head()

            def list_directory(self, _path):
                self.send_error(404)
                return None

            def end_headers(self):
                self.send_header("Cache-Control", "no-store")
                super().end_headers()

            def log_message(self, *_):
                pass
        self.server = http.server.ThreadingHTTPServer((self.host, 0), Handler)
        self.server.daemon_threads = True
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f"http://{self.host}:{self.server.server_address[1]}/{key}/"

    def stop(self) -> None:
        self.server.shutdown()
        self.server.server_close()
