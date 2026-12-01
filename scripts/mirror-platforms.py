#!/usr/bin/env python3
"""Spiegelt platforms;android-<N> aus Googles SDK-Repository als Releases android-platform-<N> (siehe Workflow)."""
import hashlib
import re
import os
import subprocess
import sys
import urllib.request
import xml.etree.ElementTree as ET

BASE = "https://dl.google.com/android/repository/"
REPO = os.environ.get("GITHUB_REPOSITORY", "scto/codeforge-tools")


def local(tag):
    return tag.rsplit("}", 1)[-1]


def packages():
    """{api: (revision, url, sha1)} – je Plattform das Archiv aus repository2-3.xml (neueste Revision)."""
    with urllib.request.urlopen(BASE + "repository2-3.xml", timeout=60) as r:
        root = ET.fromstring(r.read())
    out = {}
    for p in root.iter():
        if local(p.tag) != "remotePackage":
            continue
        path = p.get("path", "")
        if not path.startswith("platforms;android-"):
            continue
        api = path.split("android-", 1)[1]
        # 28 … 36, 36.1, 37.0 … (ohne -ext und Betas)
        if not re.fullmatch(r"\d+(\.\d+)?", api):
            continue
        rev = next((e for e in p.iter() if local(e.tag) == "revision"), None)
        major = next((e.text for e in rev.iter() if local(e.tag) == "major"), "1") if rev is not None else "1"
        for a in p.iter():
            if local(a.tag) != "archive":
                continue
            if any(local(e.tag) == "host-os" for e in a.iter()):
                continue
            url = next((e.text for e in a.iter() if local(e.tag) == "url"), None)
            sha1 = next((e.text for e in a.iter() if local(e.tag) == "checksum"), None)
            if url and sha1 and (api not in out or int(major) > int(out[api][0])):
                out[api] = (major, url, sha1)
    return out


def release_exists(tag):
    return subprocess.run(["gh", "release", "view", tag, "-R", REPO], capture_output=True).returncode == 0


def main():
    apis = os.environ.get("APIS", "28 29 30 31 32 33 34 35 36 36.1 37.0 37.1 37.2").split()
    replace = os.environ.get("REPLACE", "false") == "true"
    found = packages()
    failed = []
    for api in apis:
        tag = f"android-platform-{api}"
        if api not in found:
            print(f"android-{api}: nicht in repository2-3.xml"); failed.append(api); continue
        if release_exists(tag) and not replace:
            print(f"{tag}: vorhanden, übersprungen"); continue
        rev, url, sha1 = found[api]
        name = f"platform-{api}.zip"
        print(f"{tag}: lade {url} (r{rev})")
        urllib.request.urlretrieve(BASE + url, name)
        got = hashlib.sha1(open(name, "rb").read()).hexdigest()
        if got != sha1:
            print(f"{tag}: SHA-1 falsch ({got} statt {sha1})"); failed.append(api); continue
        sha256 = hashlib.sha256(open(name, "rb").read()).hexdigest()
        notes = (f"Android-Plattform API {api} (Revision {rev}) aus Googles SDK-Repository: {BASE}{url}\n\n"
                 f"SHA-1 (Google): {sha1}\nSHA-256: {sha256}\n\nLizenz: Android Software Development Kit License.")
        if release_exists(tag):
            subprocess.run(["gh", "release", "upload", tag, name, "--clobber", "-R", REPO], check=True)
        else:
            subprocess.run(["gh", "release", "create", tag, name, "-R", REPO, "--title", f"Android Platform {api} (r{rev})",
                            "--notes", notes], check=True)
        os.remove(name)
    if failed:
        print("Fehlgeschlagen:", " ".join(failed)); sys.exit(1)


if __name__ == "__main__":
    main()
