"""A whole map in one file (.ntmap), to carry it from one client into another: the scene, the walk grid, its names, the
three pictures of the map, and every 3D model and texture it uses. When the other client has something else under
a number, the model or texture gets a new number there and the map is changed to match.
Written from scratch for this project.
"""
from __future__ import annotations

import io
import json
import struct
import zipfile

from . import maps, mappics, models

FORMAT = 1
LIMIT = 600_000_000


def part_offsets(data: bytes) -> list[tuple[int, int]]:
    """(offset, texture) of every texture number inside the data of a model."""
    out = []
    n = struct.unpack_from("<H", data, 0x34)[0]
    p = 0x36 + n * 12 + n * 4 + n * 3
    groups = struct.unpack_from("<H", data, p)[0]
    p += 2
    for _ in range(groups):
        p += 2 + struct.unpack_from("<H", data, p)[0] * 2
    try:
        count = struct.unpack_from("<H", data, p)[0]
        p += 2
        for _ in range(count):
            parts = struct.unpack_from("<H", data, p + 38)[0]
            p += 40
            for _ in range(parts):
                out.append((p, struct.unpack_from("<i", data, p)[0]))
                p += 7
            p += 2
    except struct.error:
        pass
    return out


def with_textures(data: bytes, new: dict[int, int]) -> bytes:
    out = bytearray(data)
    for at, tex in part_offsets(data):
        if tex in new:
            struct.pack_into("<i", out, at, new[tex])
    return bytes(out)


def pack(mid: int, names: dict[str, str], scene: bytes, cells: bytes | None, model, texture) -> tuple[bytes, dict]:
    """The file and what is in it. model(key) and texture(number) give the data of an entry or None."""
    sc = maps.Scene(scene)
    got, tex, missing = {}, {}, []
    for key in sorted({sc.model_key(n) for n, _, _ in sc.objects()}):
        data = model(key)
        if data is None:
            missing.append(f"model {key}")
            continue
        got[key] = data
        for t in sorted(models.Model(data).textures()):
            if t not in tex:
                pic = texture(t)
                if pic is None:
                    if f"texture {t}" not in missing:
                        missing.append(f"texture {t}")
                else:
                    tex[t] = pic
    pics = {base: texture(base + mid) for base in mappics.ALL}
    info = {"format": FORMAT, "map": mid, "names": names, "missing": missing,
            "models": len(got), "textures": len(tex)}
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("map.json", json.dumps(info, ensure_ascii=False, indent=1))
        z.writestr("scene.bin", scene)
        if cells is not None:
            z.writestr("cells.bin", cells)
        for base, data in pics.items():
            if data is not None:
                z.writestr(f"pictures/{base:08x}.bin", data)
        for key, data in got.items():
            z.writestr(f"models/{key}.bin", data)
        for t, data in tex.items():
            z.writestr(f"textures/{t}.bin", data)
    return buf.getvalue(), info


def read(data: bytes) -> dict:
    """The content of a .ntmap file, checked: only numbers as names, nothing larger than a map can be."""
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        if sum(i.file_size for i in z.infolist()) > LIMIT:
            raise ValueError("this file is too large for a map")
        names = set(z.namelist())
        if "map.json" not in names or "scene.bin" not in names:
            raise ValueError("this is not a map file of this program")
        info = json.loads(z.read("map.json"))
        if info.get("format", 0) > FORMAT:
            raise ValueError("this map was saved by a newer version of the program")
        out = {"info": info, "scene": z.read("scene.bin"), "cells": z.read("cells.bin") if "cells.bin" in names else None,
               "pictures": {}, "models": {}, "textures": {}}
        for name in names:
            kind, _, rest = name.partition("/")
            if kind in ("pictures", "models", "textures") and rest.endswith(".bin"):
                out[kind][int(rest[:-4], 16 if kind == "pictures" else 10)] = z.read(name)
    maps.Scene(out["scene"])
    return out


def free_number(key: int, taken, step: int) -> int:
    """The next free number that belongs into the same archive file."""
    key += step
    while key in taken:
        key += step
    return key


def fit(box: dict, model, texture, model_ids, texture_ids, geo_files: int = 4, tex_files: int = 32) -> dict:
    """What has to go into the other client: {"scene", "models": {number: data}, "textures": {...}, "renamed": n}.

    model / texture give what the client has under a number; *_ids are all numbers in use there."""
    new_tex, put_tex, taken = {}, {}, set(texture_ids)
    for t, data in sorted(box["textures"].items()):
        have = texture(t)
        if have == data:
            continue
        if have is not None or t in taken:
            new_tex[t] = free_number(t, taken, tex_files)
            taken.add(new_tex[t])
        put_tex[new_tex.get(t, t)] = data
    new_mod, put_mod, taken = {}, {}, set(model_ids)
    for key, data in sorted(box["models"].items()):
        data = with_textures(data, new_tex)
        have = model(key)
        if have == data:
            continue
        if have is not None or key in taken:
            new_mod[key] = free_number(key, taken, geo_files)
            taken.add(new_mod[key])
        put_mod[new_mod.get(key, key)] = data
    sc = maps.Scene(box["scene"])
    if new_mod:
        sc.keys = [new_mod.get(k, k) for k in sc.keys]
        sc.changed = True
    return {"scene": sc.to_bytes(), "models": put_mod, "textures": put_tex, "renamed": len(new_mod) + len(new_tex)}
