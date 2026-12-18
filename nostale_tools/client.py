"""Small client tweaks in NostaleClientX.exe.

GM name colour: based on Notale-Text-Picker by Elendan and Fizo55
(https://github.com/Elendan/Notale-Text-Picker), MIT licence - see
LICENSES/MIT-Notale-Text-Picker.txt. The colour sits after the bytes 00 FF FF FF and is
stored as B, G, R, A. Changes: Python rewrite; the place is found once in the original file
(or its .bak copy) so the colour can be changed again later.
"""
from __future__ import annotations

PATTERNS = {
    # name: (bytes before the colour, default colour B G R A)
    "gm": (bytes.fromhex("00FFFFFF"), bytes.fromhex("FF6CBFFF")),
    "right_click": (bytes.fromhex("C7466F"), bytes.fromhex("78C4F5FF")),
}


def find(data: bytes, name: str) -> int:
    """Offset of the colour, or -1. Looks for the default colour first."""
    prefix, default = PATTERNS[name]
    i = data.find(prefix + default)
    return i + len(prefix) if i >= 0 else -1


def get_color(data: bytes, offset: int) -> tuple[int, int, int]:
    b, g, r, _ = data[offset:offset + 4]
    return r, g, b


def set_color(data: bytes, offset: int, rgb) -> bytes:
    r, g, b = rgb
    a = data[offset + 3]
    return data[:offset] + bytes((b, g, r, a)) + data[offset + 4:]
