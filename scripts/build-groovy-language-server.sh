#!/usr/bin/env bash
# Baut groovy-language-server (GroovyLanguageServer/groovy-language-server, Apache-2.0) für CodeForgeMobile.
# Ein einzelnes Shadow-JAR (Groovy 4, LSP4J), Java-8-Bytecode – läuft auf openjdk-17/-21 in Termux, für alle
# Architekturen gleich. Ergebnis: dist/groovy-language-server-<commit>-r<n>.jar
# Aufruf: scripts/build-groovy-language-server.sh 347d098a928707223ce44b52cc45174a6327a5f3 1   (JDK 17+ im PATH)
set -euo pipefail
COMMIT="${1:?Commit}"; REV="${2:-1}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WORK="$(mktemp -d)"; trap 'rm -rf "$WORK"' EXIT
git clone -q https://github.com/GroovyLanguageServer/groovy-language-server "$WORK/src"
cd "$WORK/src"
git checkout -q "$COMMIT"
./gradlew -q --no-daemon build -x test
OUT="$ROOT/dist/groovy-language-server-${COMMIT:0:7}-r$REV.jar"
mkdir -p "$ROOT/dist"
cp build/libs/*-all.jar "$OUT"
sha256sum "$OUT"
