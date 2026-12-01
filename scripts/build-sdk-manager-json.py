#!/usr/bin/env python3
"""Erzeugt sdk-manager.json aus catalog.json: die Einträge des SDK-Managers von CodeForgeMobile je Architektur.

Die App zeigt diese Liste sofort beim Öffnen (eingebaute Fassung, danach die von hier geladene) und gleicht danach im
Hintergrund mit `codeforge-env list` ab (installiert/Pfade). Die Regeln entsprechen build_manifest in codeforge-env:
Standardeinträge (JDK, cmdline-tools, cmake;termux, Plattformen) plus die gespiegelten Releases dieses Repos.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP = re.compile(r"(^|[^a-z])(beta|rc)([^a-z]|$)", re.I)
VERSION = re.compile(r"^[0-9]+(\.[0-9]+)+$")
ARCHES = {  # Termux-Architektur → (GH_VARIANT, AIDE_VARIANT, NU_VARIANT)
    "aarch64": ("aarch64-linux-android", "aarch64", "arm64-v8a"),
    "arm": ("armv7a-linux-androideabi", "arm", "armeabi-v7a"),
}
PLATFORMS = ["28", "29", "30", "31", "32", "33", "34", "35", "36", "36.1", "37.0", "37.1", "37.2"]


def entries(cat, arch):
    gh, aide, nu = ARCHES[arch]
    out = [("jdk;17", "17"), ("jdk;21", "21"), ("jdk;25", "25"), ("cmake;termux", "termux"), ("cmdline-tools;latest", "19.0")]
    out += [(f"platforms;android-{p}", p) for p in PLATFORMS]
    names = lambda r: [a["name"] for a in r.get("assets", [])]
    sdk = []
    for r in cat:  # msmt2018: build-tools (Version aus dem Asset) und platform-tools
        t = r["tag_name"]
        if not t.startswith("msmt-platform-tools-"):
            continue
        n = t[len("msmt-platform-tools-"):]
        if not VERSION.match(n) or SKIP.search(n):
            continue
        for a in names(r):
            m = re.match(rf"^build-tools-([0-9.]+)-{re.escape(nu)}\.zip$", a)
            if m:
                sdk.append((f"build-tools;{m.group(1)}", m.group(1)))
        if f"platform-tools-{n}-{nu}.tar.gz" in names(r):
            sdk.append((f"platform-tools;{n}", n))
    for r in cat:  # android-sdk-<v>: vollständiges SDK (nur aarch64) bzw. Binär-Archive je Architektur
        t = r["tag_name"]
        if not t.startswith("android-sdk-"):
            continue
        n = t[len("android-sdk-"):]
        if not VERSION.match(n) or SKIP.search(n):
            continue
        full = arch == "aarch64" and "android-sdk.tar.gz" in names(r)
        if full or any(re.search(rf"-{re.escape(gh)}\.(tar\.xz|tar\.gz|zip|7z)$", a) for a in names(r)):
            sdk += [(f"build-tools;{n}", n), (f"platform-tools;{n}", n)]
    for prefix, pat in (("androidide-tools-v", rf"-{re.escape(aide)}\.tar\.xz$"),
                        ("v", rf"^(buildtools_[0-9.]+|platformtools)_{re.escape(nu)}\.tar\.xz$")):
        for r in cat:
            t = r["tag_name"]
            if not t.startswith(prefix):
                continue
            n = t[len(prefix):]
            if not VERSION.match(n) or SKIP.search(n):
                continue
            if any(re.search(pat, a) for a in names(r)):
                sdk += [(f"build-tools;{n}", n), (f"platform-tools;{n}", n)]
    for prefix, kind in (("android-ndk-", "ndk"), ("cmake-", "cmake")):
        for r in cat:
            t = r["tag_name"]
            if not t.startswith(prefix):
                continue
            n = t[len(prefix):]
            if not re.match(r"^[A-Za-z0-9._-]+$", n) or SKIP.search(n):
                continue
            if any(re.search(rf"-{re.escape(gh)}\.(tar\.xz|tar\.gz|zip|7z)$", a) for a in names(r)):
                sdk.append((f"{kind};{n}", n))
    for r in cat:  # gespiegelte Plattformen ersetzen den sdkmanager-Eintrag (gleiche ID)
        m = re.match(r"^android-platform-([0-9]+(\.[0-9]+)?)$", r["tag_name"])
        if m and f"platform-{m.group(1)}.zip" in names(r):
            sdk.append((f"platforms;android-{m.group(1)}", m.group(1)))
    seen, result = set(), []
    for i, v in out + sdk:
        if i not in seen:
            seen.add(i)
            result.append({"id": i, "version": v})
    return result


def main(out=ROOT / "sdk-manager.json"):
    cat = json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))
    data = {"schema": 1, "items": {arch: entries(cat, arch) for arch in ARCHES}}
    Path(out).write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"sdk-manager.json: " + ", ".join(f"{a} {len(v)}" for a, v in data["items"].items()))


if __name__ == "__main__":
    main(*(sys.argv[1:2]))
