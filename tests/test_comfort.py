"""Own shortcuts and one database per client (the parts that need no window)."""
import os
from types import SimpleNamespace

import pytest

pytest.importorskip("tkinter")
from nostale_tools import gui_comfort as gc  # noqa: E402


def test_two_clients_have_their_own_database(monkeypatch, tmp_path):
    monkeypatch.setattr(gc, "G", SimpleNamespace(CACHE=str(tmp_path)))
    app = SimpleNamespace(game_dir=SimpleNamespace(get=lambda: app.now), now="")
    app._client_key = lambda: gc.ComfortMixin._client_key(app)
    seen = set()
    for folder in ("a/NostaleData", "b/NostaleData"):
        app.now = str(tmp_path / folder)
        seen.add(gc.ComfortMixin.tables_dir(app, "pl"))
    assert len(seen) == 2 and all(os.path.basename(d) == "tables_pl" for d in seen)


def test_keys_are_readable():
    assert gc.nice_keys("Control-Shift-M") == "Ctrl + Shift + M"
