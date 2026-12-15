#!/usr/bin/env bash
# Baut den Gradle Language Server aus microsoft/vscode-gradle (MIT) für CodeForgeMobile als einzelnes JAR.
# Patch (scripts/patches/gradle-language-server-stdio.patch): ohne Argument bzw. mit --stdio über stdin/stdout statt
# Named Pipe, keine NPE ohne initializationOptions. Java-17-Bytecode – läuft auf openjdk-17/-21 in Termux.
# Ergebnis: dist/gradle-language-server-<commit7>-r<n>.jar   Start: java -jar <jar> --stdio
# Aufruf: scripts/build-gradle-language-server.sh c640bf50d0b24a1b6a23e6d95f683a3981828be8 1   (JDK 17+ im PATH)
set -euo pipefail
COMMIT="${1:?Commit}"; REV="${2:-1}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WORK="$(mktemp -d)"; trap 'rm -rf "$WORK"' EXIT
git clone -q https://github.com/microsoft/vscode-gradle "$WORK/src"
cd "$WORK/src"
git checkout -q "$COMMIT"
git apply "$ROOT/scripts/patches/gradle-language-server-stdio.patch"
./gradlew -q --no-daemon :gradle-language-server:installDist -x spotlessJavaCheck -x spotlessCheck
LIB="$WORK/src/gradle-language-server/build/install/gradle-language-server/lib"
OUT="$ROOT/dist/gradle-language-server-${COMMIT:0:7}-r$REV.jar"
mkdir -p "$ROOT/dist"
# Alle Bibliotheken in ein JAR: Signaturen raus, META-INF/services zusammenführen, erste Klasse gewinnt.
python3 - "$LIB" "$OUT" <<'PY'
import sys, zipfile, pathlib
lib, out = pathlib.Path(sys.argv[1]), sys.argv[2]
jars = [lib / "gradle-language-server.jar"] + sorted(p for p in lib.glob("*.jar") if p.name != "gradle-language-server.jar")
seen, services = set(), {}
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("META-INF/MANIFEST.MF", "Manifest-Version: 1.0\nMain-Class: com.microsoft.gradle.GradleLanguageServer\n\n")
    seen.add("META-INF/MANIFEST.MF")
    for jar in jars:
        with zipfile.ZipFile(jar) as j:
            for info in j.infolist():
                n = info.filename
                up = n.upper()
                if info.is_dir() or up == "META-INF/MANIFEST.MF" or (up.startswith("META-INF/") and up.endswith((".SF", ".RSA", ".DSA", ".EC"))):
                    continue
                if n.startswith("META-INF/services/"):
                    services.setdefault(n, []).append(j.read(n).decode("utf-8").strip())
                    continue
                if n in seen:
                    continue
                seen.add(n)
                z.writestr(info, j.read(n))
    for n, parts in services.items():
        z.writestr(n, "\n".join(p for p in parts if p) + "\n")
PY
sha256sum "$OUT"
