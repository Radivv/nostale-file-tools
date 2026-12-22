"""Update the Windows program in place: download the new .exe next to the old one, swap the two files and start the new one. Written from scratch for this project.
"""
from __future__ import annotations

import os
import subprocess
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


def swap(exe: str, new_exe: str) -> None:
    """Put the new program in the place of the running one. Windows lets a running .exe be renamed (not deleted), so the
    old one becomes .old and goes away at the next start; when anything fails, the old one is put back."""
    old = exe + ".old"
    clean(exe)
    if os.path.exists(old):                          # still running somewhere: use another name
        old = f"{exe}.{os.getpid()}.old"
    os.replace(exe, old)
    try:
        os.replace(new_exe, exe)
    except OSError:
        os.replace(old, exe)
        raise


def clean(exe: str) -> None:
    """Remove what an earlier update left next to the program."""
    folder, name = os.path.split(os.path.abspath(exe))
    try:
        left = [f for f in os.listdir(folder) if f.startswith(name) and f.endswith(".old")]
    except OSError:
        return
    for f in left:
        try:
            os.remove(os.path.join(folder, f))
        except OSError:
            pass


def start(cmd: list[str]) -> None:
    """Start the program anew. The .exe unpacks itself into a folder of its own and tells its children about it with
    environment variables; a new start must not see them, or it would use a folder that is deleted a moment later."""
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("_MEIPASS", "_PYI_"))}
    env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
    subprocess.Popen(cmd, close_fds=True, env=env, cwd=os.path.expanduser("~"))
