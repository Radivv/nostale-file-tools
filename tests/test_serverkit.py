"""The steps to an own server (nothing is fetched or started)."""
import os
import zipfile

import pytest

from nostale_tools import serverkit as sk

YML = """MasterCommunication:
  Port: 5000
ServerName: S1-NosCore
DisplayHost: 127.0.0.1
ConnectedAccountLimit: 100
# The notice board: at most ten lines.
NoticeBoard:
  - Powered by NosCore
  - "GitHub: https://github.com/x"
WebApi:
  Port: 5001
AllClassAvailableOnCreate: false
"""


@pytest.fixture
def folder(tmp_path):
    z = tmp_path / "s.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("NosCore-master/configuration/world.yml", YML)
        f.writestr("NosCore-master/src/NosCore.WorldServer/NosCore.WorldServer.csproj", "<TargetFramework>net12.0</TargetFramework>")
    d = str(tmp_path / "server folder")
    assert sk.unpack(str(z), d) == 2
    return d


def test_settings(folder):
    assert sk.settings(folder)["notice"] == ["Powered by NosCore", "GitHub: https://github.com/x"]
    sk.set_settings(folder, "Moj-1", 20, "play.example.com", ['Witaj "graczu": śnieg', "", "b"], True)
    now = sk.settings(folder)
    assert now["name"] == "Moj-1" and now["players"] == "20" and now["all_classes"] and now["address"] == "play.example.com"
    text = open(os.path.join(folder, "server", "configuration", "world.yml"), encoding="utf-8").read()
    assert '  - "Witaj \\"graczu\\": śnieg"\n  - "b"\nWebApi:\n  Port: 5001' in text and "# The notice board" in text
    sk.set_settings(folder, "A", 1, "127.0.0.1", [], False)
    assert "NoticeBoard: []\nWebApi:" in open(os.path.join(folder, "server", "configuration", "world.yml"), encoding="utf-8").read()
    for bad in (("a b", 1, "x"), ("a", 0, "x"), ("a", 1, "x y"), ("a\nPort: 1", 1, "x")):
        with pytest.raises(ValueError):
            sk.set_settings(folder, *bad, [], False)


def test_state_and_commands(folder):
    st = sk.state(folder, lambda p: p == 5432, lambda: ["12.0.100", "8.0.1"])
    assert st["dotnet"] == (True, "12.0.100") and st["postgres"][0] and st["source"][0] and not st["build"][0] and not st["start"][0]
    assert sk.state(folder, lambda p: False, lambda: ["8.0.1"])["dotnet"][0] is False
    files = sk.commands(folder)
    text = open(os.path.join(folder, files["start"]), encoding="utf-8", newline="").read()
    assert text.count("dotnet NosCore.") == 3 and "{" + "{" not in text and "\r\n" in text and "\n" not in text.replace("\r\n", "")


def test_a_bad_archive(tmp_path):
    z = tmp_path / "s.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("top/../../x", "")
    with pytest.raises(ValueError):
        sk.unpack(str(z), str(tmp_path / "d"))
