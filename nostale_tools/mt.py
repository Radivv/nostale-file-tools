"""Machine translation of game texts through DeepL (your own API key) or a LibreTranslate server.

The marks the game fills in ([n], %s, %d, <pname>, {0}, ^X colour codes) are hidden from the translator and put
back afterwards. Nothing is sent anywhere unless you start it. Written from scratch for this project.
"""
from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request

MARK = re.compile(r"\[n\]|%[-+ #0]*\d*(?:\.\d+)?[a-zA-Z]|<[a-z_]+>|\{\d*\}|\^[A-Za-z]")
DEEPL_LANG = {"uk": "EN", "pl": "PL", "de": "DE", "fr": "FR", "es": "ES", "it": "IT", "cz": "CS", "tr": "TR",
              "ru": "RU"}
LIBRE_LANG = {"uk": "en", "cz": "cs"}


def protect(text: str) -> tuple[str, list[str]]:
    found: list[str] = []

    def sub(m):
        found.append(m.group(0))
        return f'<x i="{len(found) - 1}"/>'
    return MARK.sub(sub, text), found


def restore(text: str, found: list[str]) -> str:
    out = re.sub(r'<x\s+i="(\d+)"\s*/>', lambda m: found[int(m.group(1))] if int(m.group(1)) < len(found) else "",
                 text, flags=re.I)
    return out


def _post(url: str, data: bytes, headers: dict, timeout: int = 60) -> dict:
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def translate(texts: list[str], src: str, dst: str, service: str, key: str = "", url: str = "") -> list[str]:
    """Up to 50 texts per call to the service; returns them in the same order."""
    prot = [protect(t) for t in texts]
    out: list[str] = []
    for i in range(0, len(prot), 50):
        part = prot[i:i + 50]
        if service == "deepl":
            host = "https://api-free.deepl.com" if key.endswith(":fx") else "https://api.deepl.com"
            fields = [("text", p[0]) for p in part] + [("source_lang", DEEPL_LANG.get(src, src.upper())),
                                                      ("target_lang", DEEPL_LANG.get(dst, dst.upper())),
                                                      ("tag_handling", "xml"), ("ignore_tags", "x")]
            res = _post(host + "/v2/translate", urllib.parse.urlencode(fields).encode(),
                        {"Authorization": f"DeepL-Auth-Key {key}",
                         "Content-Type": "application/x-www-form-urlencoded"})
            got = [t["text"] for t in res["translations"]]
        else:
            body = {"q": [p[0] for p in part], "source": LIBRE_LANG.get(src, src), "target": LIBRE_LANG.get(dst, dst),
                    "format": "html"}
            if key:
                body["api_key"] = key
            res = _post(url.rstrip("/") + "/translate", json.dumps(body).encode(),
                        {"Content-Type": "application/json"})
            got = res["translatedText"]
            got = got if isinstance(got, list) else [got]
        out += [restore(g, p[1]) for g, p in zip(got, part)]
    return out
