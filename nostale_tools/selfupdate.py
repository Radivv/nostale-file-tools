"""Update the Windows program in place: download the new .exe next to the old one, then a tiny batch file waits
until the program has closed, swaps the files and starts the new one. Written from scratch for this project.
"""
from __future__ import annotations

import os
import urllib.request

ASSET = "https://github.com/Radivv/nostale-file-tools/releases/latest/download/NosTaleFileTools.exe"


def download(dest: str, url: str = ASSET, progress=None, opener=urllib.request.urlopen) -> int:
    req = urllib.request.Request(url, headers={"User-Agent": "nostale-file-tools"})
    tmp = dest + ".part"
    n = 0
    with opener(req, timeout=60) as r, open(tmp, "wb") as f:  # noqa: S310 - fixed https address
        total = int(r.headers.get("Content-Length") or 0)
        while True:
            chunk = r.read(1 << 16)
            if not chunk:
                break
            f.write(chunk)
            n += len(chunk)
            if progress:
                progress(n, total)
    with open(tmp, "rb") as f:
        head = f.read(2)
    if head != b"MZ" or n < 1_000_000:
        os.remove(tmp)
        raise ValueError("the download is not a Windows program - try again later")
    os.replace(tmp, dest)
    return n


def swap_script(old_exe: str, new_exe: str, pid: int) -> str:
    """Batch file: wait for the program (pid) to end, keep the old exe as .old, put the new one in, start it."""
    return "\r\n".join([
        "@echo off",
        ":wait",
        f'tasklist /FI "PID eq {pid}" 2>NUL | find "{pid}" >NUL',
        "if not errorlevel 1 (timeout /t 1 /nobreak >NUL & goto wait)",
        f'if exist "{old_exe}.old" del /f /q "{old_exe}.old"',
        f'move /y "{old_exe}" "{old_exe}.old" >NUL',
        f'move /y "{new_exe}" "{old_exe}" >NUL',
        f'start "" "{old_exe}"',
        '(goto) 2>NUL & del "%~f0"',
        ""])
