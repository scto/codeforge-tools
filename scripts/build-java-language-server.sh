#!/usr/bin/env bash
# Baut java-language-server (georgewfraser, MIT) aus upstream/java-language-server für CodeForgeMobile.
# Ziel Java 17 (läuft auf openjdk-17 und -21 in Termux), reine JVM-Jars, daher für alle Architekturen gleich.
# Ergebnis: dist/java-language-server-<version>-r<n>.tar.gz mit classpath/*.jar und LICENSE.md.
# Aufruf: scripts/build-java-language-server.sh 0.2.49 1   (JAVA_HOME = JDK 17, Maven im PATH)
set -euo pipefail
VERSION="${1:?Version}"; REV="${2:-1}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SRC="$ROOT/upstream/java-language-server"
WORK="$(mktemp -d)"; trap 'rm -rf "$WORK"' EXIT
cp -r "$SRC"/. "$WORK/src-tree"
cd "$WORK/src-tree"
mvn -q -B package -DskipTests
mkdir -p "$WORK/out/classpath"
cp dist/classpath/*.jar "$WORK/out/classpath/"
cp LICENSE.md "$WORK/out/"
OUT="$ROOT/dist/java-language-server-$VERSION-r$REV.tar.gz"
mkdir -p "$ROOT/dist"
tar --sort=name --mtime=@0 --owner=0 --group=0 --numeric-owner -C "$WORK/out" -cf - . | gzip -n -9 > "$OUT"
sha256sum "$OUT"
