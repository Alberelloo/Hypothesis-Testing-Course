#!/usr/bin/env bash
# Полный офлайн-прогон AI-цикла в Linux-контейнере (замена удалённому серверу).
# Требует Docker. Сеть нужна только на первый pip install.
set -u
CASE="${1:-p5-group}"
SOLUTION="${2:-}"
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../.." && pwd)"

docker info >/dev/null 2>&1 || { echo "Docker не запущен"; exit 2; }

CMD="pip install -q -r ai-track/requirements.txt && python ai-track/rehearsal/run.py --case $CASE --workdir /tmp/reh"
[ -n "$SOLUTION" ] && CMD="$CMD --solution $SOLUTION"
CMD="$CMD; echo '--- summary ---'; cat /tmp/reh/rehearsal-summary.json"

docker run --rm -v "$REPO:/w" -w /w python:3.12-slim bash -lc "$CMD"
