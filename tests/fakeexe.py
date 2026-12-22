"""A made-up program with two mouse cursors, for the tests."""
import struct


def dib(color):
    return struct.pack("<IiiHHIIiiII", 40, 32, 64, 1, 24, 0, 3200, 0, 0, 0, 0) + bytes(color) * 1024 + b"\xf0\0\0\0" * 32


def program():
    """One section with: cursor 5, group "HANDCURSOR" -> 5, moving "TALKANICURSOR" with two pictures."""
    icon = lambda c: struct.pack("<3H4B2HII", 0, 2, 1, 32, 32, 0, 0, 3, 4, 3240, 22) + dib(c)  # noqa: E731
    chunk = lambda k, d: k + struct.pack("<I", len(d)) + d  # noqa: E731
    ani = chunk(b"RIFF", b"ACON" + chunk(b"anih", bytes(36)) + chunk(b"LIST", b"fram" + chunk(b"icon", icon((1, 2, 3))) + chunk(b"icon", icon((4, 5, 6)))))
    blobs = [struct.pack("<2H", 7, 9) + dib((10, 20, 30)), struct.pack("<3H", 0, 2, 1) + struct.pack("<4HIH", 32, 64, 24, 1, 3244, 5), ani]
    ids = [(1, 5), (12, "HANDCURSOR"), ("ANICURSOR", "TALKANICURSOR")]
    names, data = b"", b""
    tree = bytearray(4096)
    dirs, name_at, leaf_at, blob_at = 0, 1024, 2048, 4096
    order = [2, 0, 1]                                        # named types come first
    struct.pack_into("<IIHHHH", tree, 0, 0, 0, 0, 0, 1, 2)
    pos = 16 + 24

    def name(v):
        nonlocal name_at
        if isinstance(v, int):
            return v
        raw = struct.pack("<H", len(v)) + v.encode("utf-16le")
        tree[name_at:name_at + len(raw)] = raw
        name_at += len(raw) + 2
        return (name_at - len(raw) - 2) | 1 << 31
    for k, i in enumerate(order):
        a, b = pos, pos + 24
        struct.pack_into("<2I", tree, 16 + 8 * k, name(ids[i][0]), a | 1 << 31)
        s = isinstance(ids[i][1], str)
        struct.pack_into("<IIHHHH2I", tree, a, 0, 0, 0, 0, int(s), int(not s), name(ids[i][1]), b | 1 << 31)
        struct.pack_into("<IIHHHH2I", tree, b, 0, 0, 0, 0, 0, 1, 0, leaf_at)
        struct.pack_into("<4I", tree, leaf_at, 0x1000 + blob_at + len(data), len(blobs[i]), 0, 0)
        leaf_at, pos, data = leaf_at + 16, b + 24, data + blobs[i]
    body = bytes(tree) + data
    head = bytearray(1024)
    head[:2] = b"MZ"
    struct.pack_into("<I", head, 60, 64)
    head[64:68] = b"PE\0\0"
    struct.pack_into("<H", head, 70, 1)
    struct.pack_into("<H", head, 84, 224)
    struct.pack_into("<H", head, 88, 0x10B)
    struct.pack_into("<2I", head, 88 + 96 + 16, 0x1000, len(body))
    struct.pack_into("<8s4I", head, 88 + 224, b".rsrc", len(body), 0x1000, len(body), 1024)
    return bytes(head) + body
