"""An own server from nothing, step by step: what is there already, and the files and commands for the next step.

The server is NosCore (https://github.com/NosCoreIO/NosCore, MIT), a project of its own; the steps follow its
documentation/getting-started.md. Every command is written into a small .cmd file first, so that you can read it and run it
again without this program. Written from scratch for this project."""
from __future__ import annotations

import glob
import os
import re
import shutil
import socket
import subprocess
import urllib.request
import zipfile

SOURCE = "https://github.com/NosCoreIO/NosCore/archive/refs/heads/master.zip"
PAGES = {"dotnet": "https://dotnet.microsoft.com/download/dotnet/11.0", "postgres": "https://www.postgresql.org/download/windows/",
         "client": "https://github.com/NosCoreIO/NosCore.DeveloperTools", "help": "https://github.com/NosCoreIO/NosCore/blob/master/documentation/getting-started.md"}
STEPS = ("dotnet", "postgres", "source", "data", "settings", "build", "fill", "world", "start", "client")
PORTS = {"master": 5000, "login": 4000, "world": 1337}


def dotnet_needed(folder: str) -> int:
    """The .NET version the server is written for (read from its project file; 11 when it is not there yet)."""
    for f in glob.glob(os.path.join(folder, "server", "src", "NosCore.WorldServer", "*.csproj")) + [os.path.join(folder, "server", "Directory.Build.props")]:
        try:
            with open(f, encoding="utf-8-sig") as fh:
                m = re.search(r"<TargetFrameworks?>\s*net(\d+)\.", fh.read())
        except OSError:
            continue
        if m:
            return int(m[1])
    return 11


def sdks(run=subprocess.run) -> list[str]:
    exe = shutil.which("dotnet") or next((p for p in (r"C:\Program Files\dotnet\dotnet.exe",) if os.path.isfile(p)), None)
    if not exe:
        return []
    try:
        out = run([exe, "--list-sdks"], capture_output=True, text=True, timeout=20, **({"creationflags": 0x08000000} if os.name == "nt" else {})).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    return [line.split()[0] for line in out.splitlines() if line.strip()]


def listening(port: int, host: str = "127.0.0.1") -> bool:
    try:
        with socket.create_connection((host, port), .4):
            return True
    except OSError:
        return False


def psql() -> str | None:
    """psql.exe of the newest PostgreSQL on this computer."""
    found = shutil.which("psql")
    if found:
        return found
    have = glob.glob(r"C:\Program Files\PostgreSQL\*\bin\psql.exe")
    return max(have, key=lambda p: int("".join(c for c in p.split(os.sep)[-3] if c.isdigit()) or 0)) if have else None


def out_dir(folder: str) -> str | None:
    """Where the built server is."""
    have = [os.path.dirname(p) for p in glob.glob(os.path.join(folder, "server", "build", "net*", "NosCore.WorldServer.dll"))]
    return max(have, key=os.path.getmtime) if have else None


def state(folder: str, look=listening, tools=sdks) -> dict[str, tuple[bool | None, str]]:
    """{step: (done, what was seen)}; None = cannot be told from here."""
    need, have = dotnet_needed(folder), tools()
    fits = [v for v in have if v.split(".")[0] == str(need)]
    world = os.path.join(folder, "server", "configuration", "world.yml")
    note = os.path.join(folder, "steps.txt")
    done = set()
    if os.path.isfile(note):
        with open(note, encoding="utf-8") as f:
            done = set(f.read().split())
    data = os.path.join(folder, "parser")
    n = len(glob.glob(os.path.join(data, "map", "*")))
    built = out_dir(folder)
    up = [k for k, p in PORTS.items() if look(p)]
    return {"dotnet": (bool(fits), ", ".join(fits or have)), "postgres": (look(5432), "localhost:5432"),
            "source": (os.path.isfile(world), ""), "data": (n > 0 and os.path.isfile(os.path.join(data, "Item.dat")), str(n) if n else ""),
            "settings": ("settings" in done, ""), "build": (bool(built), ""), "fill": (None if "fill" not in done else True, ""),
            "world": (None if "world" not in done else True, ""), "start": (len(up) == len(PORTS), ", ".join(up)), "client": (None, "")}


def mark(folder: str, step: str) -> None:
    path = os.path.join(folder, "steps.txt")
    old = ""
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as f:
            old = f.read()
    if step not in old.split():
        with open(path, "w", encoding="utf-8") as f:
            f.write((old + " " + step).strip())


def unpack(path: str, folder: str) -> int:
    """The source zip of GitHub into folder/server (without its top folder). Settings that are there already stay."""
    dest, n = os.path.join(folder, "server"), 0
    with zipfile.ZipFile(path) as z:
        for i in z.infolist():
            parts = i.filename.split("/")[1:]
            if i.is_dir() or not parts or not parts[-1]:
                continue
            if any(p in ("", ".", "..") or ":" in p or "\\" in p for p in parts):
                raise ValueError(f"this archive names a file outside its folder: {i.filename!r}")
            to = os.path.join(dest, *parts)
            if parts[0] == "configuration" and os.path.isfile(to):
                continue
            os.makedirs(os.path.dirname(to), exist_ok=True)
            with z.open(i) as a, open(to, "wb") as b:
                shutil.copyfileobj(a, b)
            n += 1
    return n


def fetch_source(folder: str, progress=None, opener=urllib.request.urlopen) -> int:
    os.makedirs(folder, exist_ok=True)
    tmp = os.path.join(folder, "source.zip")
    with opener(urllib.request.Request(SOURCE, headers={"User-Agent": "nostale-file-tools"}), timeout=60) as r, open(tmp, "wb") as f:  # noqa: S310
        n = 0
        for part in iter(lambda: r.read(1 << 16), b""):
            f.write(part)
            n += len(part)
            if progress:
                progress(n)
    try:
        return unpack(tmp, folder)
    finally:
        os.remove(tmp)


# ---------------------------------------------------------------- settings
def _quote(text: str) -> str:
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ") + '"'


def settings(folder: str) -> dict:
    with open(os.path.join(folder, "server", "configuration", "world.yml"), encoding="utf-8-sig") as f:
        text = f.read()
    get = lambda k: (re.search(rf"(?m)^{k}:\s*(.*?)\s*$", text) or [None, ""])[1].strip('"')  # noqa: E731
    m = re.search(r"(?m)^NoticeBoard:\s*\n((?:- .*\n|  - .*\n)*)", text)
    lines = [x.strip()[2:].strip().strip('"') for x in m[1].splitlines()] if m else []
    return {"name": get("ServerName"), "players": get("ConnectedAccountLimit"), "address": get("DisplayHost"), "notice": lines,
            "all_classes": get("AllClassAvailableOnCreate").lower() == "true"}


def set_settings(folder: str, name: str, players: int, address: str, notice: list[str], all_classes: bool) -> None:
    """Change these lines of world.yml; everything else, comments too, stays as it is."""
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,20}", name):
        raise ValueError("the name of the server may have letters, numbers, - and _ (no spaces, at most 20)")
    if not re.fullmatch(r"[A-Za-z0-9.-]{1,120}", address):
        raise ValueError("the address is an IP number or a name such as play.example.com")
    if not 1 <= players <= 10000:
        raise ValueError("between 1 and 10000 players")
    path = os.path.join(folder, "server", "configuration", "world.yml")
    with open(path, encoding="utf-8-sig") as f:
        text = f.read()
    for key, value in (("ServerName", name), ("ConnectedAccountLimit", str(players)), ("DisplayHost", address),
                       ("AllClassAvailableOnCreate", "true" if all_classes else "false")):
        text, n = re.subn(rf"(?m)^{key}:.*$", lambda _m, k=key, v=value: f"{k}: {v}", text, count=1)
        if not n:
            raise ValueError(f"world.yml has no line {key} - the server has changed since this program was made")
    notice = [x.strip() for x in notice if x.strip()][:10]
    block = "NoticeBoard:\n" + "".join(f"  - {_quote(x)}\n" for x in notice) if notice else "NoticeBoard: []\n"
    text = re.sub(r"(?m)^NoticeBoard:.*\n(?:(?:- |  - ).*\n)*", lambda _m: block, text, count=1)
    if not os.path.isfile(path + ".bak"):
        shutil.copyfile(path, path + ".bak")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    mark(folder, "settings")


# ---------------------------------------------------------------- the commands
def commands(folder: str) -> dict[str, str]:
    """Write the .cmd files. {step: file name}"""
    ps = psql() or "psql"
    head = '@echo off\r\nchcp 65001 >nul\r\ncd /d "%~dp0"\r\n'
    find = ('for /d %%D in ("%~dp0server\\build\\net*") do if exist "%%D\\NosCore.WorldServer.dll" set "BUILT=%%D"\r\n'
            'if not defined BUILT (echo Build the server first: 1 build.cmd & pause & exit /b 1)\r\ncd /d "%BUILT%"\r\n')
    ask = ('if not defined DB_PASSWORD set /p "DB_PASSWORD=Password of your PostgreSQL (Enter = password): "\r\n'
           'if not defined DB_PASSWORD set "DB_PASSWORD=password"\r\n')
    wait = ('powershell -NoProfile -Command "$t=0; while($t -lt 90){{ try{{ (New-Object Net.Sockets.TcpClient(\'127.0.0.1\',{port})).Close(); exit 0 }}'
            'catch{{ Start-Sleep 1; $t++ }} }}; exit 1"\r\nif errorlevel 1 (echo {name} did not start - read its window. & pause & exit /b 1)\r\n')
    files = {
        "build": ("1 build.cmd", head + 'cd server\r\ndotnet build NosCore.sln\r\npause\r\n'),
        "fill": ("2 fill database.cmd", head + ask + find + 'dotnet NosCore.Parser.dll --folder "%~dp0parser"\r\npause\r\n'),
        "world": ("3 my world.cmd", head + ask + 'set "PGPASSWORD=%DB_PASSWORD%"\r\n'
                  f'"{ps}" -h localhost -U postgres -d noscore -v ON_ERROR_STOP=1 -q -f "world.sql"\r\n'
                  'if errorlevel 1 (echo Nothing was changed.) else (echo Your world is in the database. Restart the server.)\r\npause\r\n'),
        "start": ("4 start server.cmd", head + ask + find + 'start "Master" dotnet NosCore.MasterServer.dll\r\n' + wait.format(port=5000, name="Master") +
                  'start "Login" dotnet NosCore.LoginServer.dll\r\n' + wait.format(port=4000, name="Login") +
                  'start "World" dotnet NosCore.WorldServer.dll\r\n' + wait.format(port=1337, name="World") +
                  'echo The server is running. Stop the window "World" with Ctrl+C, so that it saves the characters.\r\npause\r\n')}
    tool = lambda n: os.path.join(os.path.dirname(ps), n + (".exe" if ps.lower().endswith(".exe") else "")) if os.path.dirname(ps) else n  # noqa: E731
    pw = 'set "PGPASSWORD=%DB_PASSWORD%"\r\n'
    files["backup"] = ("5 keep a copy.cmd", head + ask + pw + 'if not exist copies mkdir copies\r\n'
                       'for /f %%T in (\'powershell -NoProfile -Command "Get-Date -Format yyyy-MM-dd_HH-mm"\') do set "NOW=%%T"\r\n'
                       f'"{tool("pg_dump")}" -h localhost -U postgres -Fc -f "copies\\%NOW%.dump" noscore\r\n'
                       'if errorlevel 1 (echo No copy was made.) else (echo The copy is copies\\%NOW%.dump)\r\npause\r\n')
    files["restore"] = ("6 go back to a copy.cmd", head + 'echo The characters and everything else become what they were in the copy. Stop the server first.\r\n'
                        'echo.\r\ndir /b /o-n copies\\*.dump\r\necho.\r\nset /p "WHICH=Name of the copy (nothing = stop): "\r\nif not defined WHICH exit /b 0\r\n'
                        'if not exist "copies\\%WHICH%" (echo There is no such copy. & pause & exit /b 1)\r\n' + ask + pw +
                        f'"{tool("pg_restore")}" -h localhost -U postgres -d noscore --clean --if-exists --single-transaction "copies\\%WHICH%"\r\n'
                        'if errorlevel 1 (echo Nothing was changed.) else (echo Done.)\r\npause\r\n')
    os.makedirs(folder, exist_ok=True)
    for name, text in files.values():
        with open(os.path.join(folder, name), "w", encoding="utf-8", newline="") as f:
            f.write(text)
    return {k: v[0] for k, v in files.items()}
