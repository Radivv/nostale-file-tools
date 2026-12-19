"""Game sounds: music files next to the data and the snd.pck sound pack.

Music sits in ``NostaleData/wave`` as plain MP3 files whose extension is the track number
(``BGM (1).30000``).  Sound effects are packed into ``snd.pck`` ("DelDX Pack File"):

    1 + 16 bytes   Pascal string "DelDX Pack File "
    3 bytes        padding
    u32            version (10)
    u32            number of entries
    entries        68 bytes Pascal string (name, EUC-KR, ends in ".<id>.wav"), u32 offset, u32 size

The data of each entry is an ordinary RIFF/WAVE file.
"""
from __future__ import annotations

import os
import struct

MAGIC = "DelDX Pack File"
_ENTRY = 76


def kind_of(path: str) -> str:
    """'mp3', 'wav', 'ogg', 'mid' or '' - by the first bytes, because the game uses number extensions."""
    ext = os.path.splitext(path)[1].lower()
    if ext in (".wav", ".mp3", ".ogg", ".mid"):
        return ext[1:]
    try:
        with open(path, "rb") as f:
            head = f.read(12)
    except OSError:
        return ""
    if head[:3] == b"ID3" or (len(head) > 1 and head[0] == 0xFF and head[1] & 0xE0 == 0xE0):
        return "mp3"
    if head[:4] == b"RIFF" and head[8:12] == b"WAVE":
        return "wav"
    if head[:4] == b"OggS":
        return "ogg"
    if head[:4] == b"MThd":
        return "mid"
    return ""


class Pack:
    """Read-only view of snd.pck."""

    def __init__(self, path: str):
        self.path = path
        self.entries: list[tuple[str, int, int, int]] = []      # name, sound id, offset, size
        with open(path, "rb") as f:
            head = f.read(28)
            if len(head) < 28 or head[1:16].decode("latin-1") != MAGIC:
                raise ValueError("not a DelDX sound pack")
            count = struct.unpack_from("<I", head, 24)[0]
            table = f.read(count * _ENTRY)
        total = os.path.getsize(path)
        for i in range(min(count, len(table) // _ENTRY)):
            rec = table[i * _ENTRY:(i + 1) * _ENTRY]
            raw = rec[1:1 + min(rec[0], 67)]
            offset, size = struct.unpack_from("<II", rec, 68)
            if offset + size > total:
                continue
            try:
                name = raw.decode("euc-kr")
            except UnicodeDecodeError:
                name = raw.decode("latin-1")
            parts = name.rsplit(".", 2)
            sid = int(parts[-2]) if len(parts) == 3 and parts[-2].isdigit() else -1
            self.entries.append((name, sid, offset, size))

    def __len__(self) -> int:
        return len(self.entries)

    def data(self, index: int) -> bytes:
        _, _, offset, size = self.entries[index]
        with open(self.path, "rb") as f:
            f.seek(offset)
            return f.read(size)

    def file_name(self, index: int) -> str:
        name, sid, _, _ = self.entries[index]
        return f"sound_{sid}.wav" if sid >= 0 else f"sound_{index:05d}.wav"

    def extract_all(self, out_dir: str) -> int:
        os.makedirs(out_dir, exist_ok=True)
        done = 0
        used: set[str] = set()
        with open(self.path, "rb") as f:
            for i, (_, _, offset, size) in enumerate(self.entries):
                name = self.file_name(i)
                if name in used:                         # a few ids are in the pack twice
                    name = f"{name[:-4]}_{i}.wav"
                used.add(name)
                f.seek(offset)
                with open(os.path.join(out_dir, name), "wb") as o:
                    o.write(f.read(size))
                done += 1
        return done

    def replace(self, changes: dict[int, bytes], out_path: str | None = None) -> None:
        """Write the pack again with other .wav data for some entries ({index: data}); offsets are rebuilt.

        The file is written next to the pack and swapped in at the end, so a failure leaves the pack as it was."""
        for data in changes.values():
            if data[:4] != b"RIFF" or data[8:12] != b"WAVE":
                raise ValueError("sounds in the pack must be .wav files")
        with open(self.path, "rb") as src:
            head = src.read(28)
            count = struct.unpack_from("<I", head, 24)[0]
            table = bytearray(src.read(count * _ENTRY))
            if count != len(self.entries):
                raise ValueError("this pack has entries the tool could not read - it is left as it is")
            target = out_path or self.path
            tmp = target + ".tmp"
            offset = 28 + len(table)
            new_entries = []
            with open(tmp, "wb") as out:
                out.write(head)
                out.write(table)                               # placeholder, written again below
                for i, (name, sid, off, size) in enumerate(self.entries):
                    if i in changes:
                        data = changes[i]
                    else:
                        src.seek(off)
                        data = src.read(size)
                    out.write(data)
                    struct.pack_into("<II", table, i * _ENTRY + 68, offset, len(data))
                    new_entries.append((name, sid, offset, len(data)))
                    offset += len(data)
                out.seek(28)
                out.write(table)
        os.replace(tmp, target)
        if target == self.path:
            self.entries = new_entries


# ---------------------------------------------------------------- .wav helpers (16-bit PCM)
def wav_info(data: bytes) -> dict | None:
    """{channels, rate, bits, start, size, seconds} of a RIFF/WAVE file, or None when it is not plain PCM."""
    if data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        return None
    p, fmt = 12, None
    while p + 8 <= len(data):
        tag, size = data[p:p + 4], struct.unpack_from("<I", data, p + 4)[0]
        if tag == b"fmt ":
            kind, ch, rate, _, _, bits = struct.unpack_from("<HHIIHH", data, p + 8)
            fmt = (kind, ch, rate, bits)
        elif tag == b"data" and fmt:
            kind, ch, rate, bits = fmt
            size = min(size, len(data) - p - 8)
            step = ch * bits // 8
            return {"pcm": kind == 1, "channels": ch, "rate": rate, "bits": bits, "start": p + 8, "size": size,
                    "seconds": size / (rate * step) if rate and step else 0.0}
        p += 8 + size + (size & 1)
    return None


def _rebuild(data: bytes, info: dict, body: bytes) -> bytes:
    head = bytearray(data[:info["start"]])
    struct.pack_into("<I", head, info["start"] - 4, len(body))
    out = bytes(head) + body
    return out[:4] + struct.pack("<I", len(out) - 8) + out[8:]


def trim(data: bytes, start: float = 0.0, end: float | None = None) -> bytes:
    """Cut a .wav to the part between two times in seconds."""
    info = wav_info(data)
    if not info:
        raise ValueError("not a .wav file")
    step = info["channels"] * info["bits"] // 8
    a = max(0, int(start * info["rate"])) * step
    b = info["size"] if end is None else min(info["size"], int(end * info["rate"]) * step)
    if b <= a:
        raise ValueError("the end must be after the start")
    return _rebuild(data, info, data[info["start"] + a:info["start"] + b])


def loudness(data: bytes) -> float:
    """Average level (RMS) of a 16-bit PCM .wav, 0 when it cannot be measured."""
    info = wav_info(data)
    if not info or not info["pcm"] or info["bits"] != 16 or info["size"] < 2:
        return 0.0
    n = info["size"] // 2
    step = max(1, n // 20000)                             # a sample of the samples is plenty
    vals = struct.unpack_from(f"<{n}h", data, info["start"])[::step]
    return (sum(v * v for v in vals) / len(vals)) ** 0.5


def match_volume(data: bytes, reference: bytes) -> bytes:
    """data made about as loud as reference (both 16-bit PCM); returned unchanged when that is not possible."""
    have, want = loudness(data), loudness(reference)
    info = wav_info(data)
    if not have or not want or not info:
        return data
    k = want / have
    n = info["size"] // 2
    vals = struct.unpack_from(f"<{n}h", data, info["start"])
    peak = max(1, max(abs(v) for v in vals))
    k = min(k, 32767 / peak)                              # never clip
    body = struct.pack(f"<{n}h", *(int(v * k) for v in vals))
    return _rebuild(data, info, body + data[info["start"] + n * 2:info["start"] + info["size"]])
