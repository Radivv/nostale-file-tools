"""The 3D map: turns a scene, its models and the walk grid into compact data for the page in map3d_page.py, and a small
web server that only this computer can reach.  Written from scratch for this project.

The page draws with the graphics card (WebGL 2) in a browser window; every change goes back to the program, which
applies it to the same scene the flat map editor works on.
"""
from __future__ import annotations

import json
import secrets
import struct
import threading
from array import array
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import maps, models


def tree_of(m) -> tuple[list, float]:
    """([[parent, position, turn, size, {"p": times + values, "q": ..., "s": ...}]], seconds of one round) of a model with
    moving parts. Turns as drawing programs write them."""
    turn = lambda q: [round(-q[0] / 32767, 5), round(-q[1] / 32767, 5), round(-q[2] / 32767, 5), round(q[3] / 32767, 5)]
    rows, last = [], 0
    for o in m.objects:
        pos, quat, scale = o["own"]
        moves = {}
        for short, name in (("p", "pos"), ("q", "quat"), ("s", "scale")):
            keys = o.get("moves", {}).get(name)
            if keys:
                last = max(last, keys[-1][0])
                moves[short] = [[round(t / models.TICKS, 4), *(turn(v) if short == "q" else [round(x, 5) for x in v])]
                                for t, v in keys]
        rows.append([-1 if o["parent"] is None else o["parent"], [round(x, 5) for x in pos], turn(quat),
                     [round(x, 5) for x in scale], moves])
    return rows, round(last / models.TICKS, 4)


def build_models(keys, model_of) -> tuple[dict, bytes]:
    """({key: {"parts": [[texture, first vertex, count]], "box": [...]}}, vertices) - 8 x f32 per vertex:
    position, normal, uv; triangles without an index, models one after the other. Models with moving parts also have
    "tree" and "time" (tree_of), the number of the object at the end of every part, and corners that are not placed yet."""
    meta: dict = {}
    out = array("f")
    n = 0
    for key in keys:
        try:
            m = model_of(key)
        except Exception:  # noqa: BLE001
            m = None
        if m is None or not m.objects:
            continue
        by_tex: dict = {}
        moving = any("moves" in o for o in m.objects)
        for tex, (a, b, c), uvs in models.loose_triangles(m) if moving else models.triangles(m):
            ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
            vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
            nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
            ln = (nx * nx + ny * ny + nz * nz) ** 0.5 or 1.0
            nx, ny, nz = nx / ln, ny / ln, nz / ln
            buf = by_tex.setdefault(tex, array("f"))
            for (x, y, z), (u, v) in zip((a, b, c), uvs):
                buf.extend((x, y, z, nx, ny, nz, u, v))
        parts = []
        for tex, buf in by_tex.items():
            count = len(buf) // 8
            parts.append([tex[0], n, count, tex[1]] if moving else [tex, n, count])
            out.extend(buf)
            n += count
        if parts:
            meta[str(key)] = {"parts": parts, "box": [round(x, 4) for x in m.box]}
            if moving:
                meta[str(key)]["tree"], meta[str(key)]["time"] = tree_of(m)
    if struct.pack("=H", 1) != struct.pack("<H", 1):          # the page reads little endian
        out.byteswap()
    return meta, out.tobytes()


def obj_row(i: int, scene, n) -> list:
    """[id, model, kind, x, y, z, qx, qy, qz, qw, scale, r, g, b, a, adds light] - the turn as drawing programs write it."""
    x, y, z, w = (v / 32767.0 for v in n.quat)
    b, g, r, a = n.color
    p = n.pos
    live = n.extra3 and any(v != -1 for v in n.extra3[:3])
    return [i, scene.model_key(n), n.kind, round(p[0], 4), round(p[1], 4), round(p[2], 4),
            round(-x, 5), round(-y, 5), round(-z, 5), round(w, 5), round(n.scale, 5), r, g, b, a,
            1 if n.extra3 and n.extra3[5] != 771 else 0, *([list(n.extra3[:3]) if live else None, 1] if n.extra3 and n.extra3[6] else [list(n.extra3[:3])] if live else [])]


def scene_info(scene, cells=None) -> dict:
    return {"bounds": [round(v, 3) for v in scene.scene_bounds], "ambient": scene.ambient, "sun": scene.diffuse,
            "fogColor": scene.fog_color, "fog": [v * 150 / 255 for v in scene.fog],
            "cells": [cells.w, cells.h] if cells else None}


def new_node(scene, key: int, box, x: float, y: float, z: float, scale: float = 1.0):
    """A new object of a model that need not be on the map yet; it can be made larger and turned (kind 2)."""
    x0, y0, z0, x1, y1, z1 = (v * scale for v in box)
    r = ((x1 - x0) ** 2 + (y1 - y0) ** 2 + (z1 - z0) ** 2) ** 0.5 / 2
    n = maps.Node(2, geom=[0, bytes([255] * 4), x0, y0, z0, x1, y1, z1, (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, r,
                           0.0, 0.0, 0.0, 0, 0, 0, 32767], extra2=[float(scale), 0])
    node, sib, chain = scene.paste(n, key, x, z)
    scene.set_pos(node, chain, x, y, z)
    return node, sib, chain


# ---------------------------------------------------------------- the server
class Server:
    """Answers only 127.0.0.1, only with the secret in the address, and only pages of its own address.

    ask(name, data) runs in the program and returns (content type, bytes) or raises KeyError / ValueError."""

    def __init__(self, ask) -> None:
        self.token = secrets.token_urlsafe(18)
        outer = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *a):
                pass

            def _send(self, code: int, kind: str = "text/plain", body: bytes = b"") -> None:
                self.send_response(code)
                self.send_header("Content-Type", kind)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("Referrer-Policy", "no-referrer")
                self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'unsafe-inline'; style-src "
                                 "'unsafe-inline'; img-src 'self' blob: data:; frame-ancestors 'none'")
                self.end_headers()
                self.wfile.write(body)

            def _run(self, data) -> None:
                # the Host check stops other sites from reaching the server under a name of their own
                parts = self.path.split("?")[0].split("/", 2)
                if self.headers.get("Host") != f"127.0.0.1:{outer.port}" or len(parts) < 3 \
                        or not secrets.compare_digest(parts[1].encode(), outer.token.encode()):
                    self._send(404)
                    return
                try:
                    kind, body = ask(parts[2], data)
                except KeyError:
                    self._send(404)
                except ValueError as e:
                    self._send(400, "text/plain; charset=utf-8", str(e).encode())
                except Exception as e:  # noqa: BLE001
                    self._send(500, "text/plain; charset=utf-8", str(e).encode())
                else:
                    self._send(200, kind, body)

            def do_GET(self):
                self._run(None)

            def do_POST(self):
                origin = self.headers.get("Origin")
                n = int(self.headers.get("Content-Length") or 0)
                if n > 1 << 20 or origin not in (None, f"http://127.0.0.1:{outer.port}"):
                    self.close_connection = True
                    self._send(403)
                    return
                raw = self.rfile.read(n)
                try:
                    data = json.loads(raw or b"{}")
                except ValueError:
                    self._send(400)
                    return
                self._run(data)
        self.http = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.http.daemon_threads = True
        self.http.handle_error = lambda *a: None             # the page was closed while it was being answered
        self.port = self.http.server_address[1]
        threading.Thread(target=self.http.serve_forever, daemon=True).start()

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.port}/{self.token}/"

    def stop(self) -> None:
        self.http.shutdown()
        self.http.server_close()
