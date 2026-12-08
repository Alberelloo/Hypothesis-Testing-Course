#!/usr/bin/env bash
# Полный офлайн-прогон AI-цикла в Linux-контейнере (замена удалённому серверу).
# Требует Docker. Первый запуск собирает образ ai-track-runner.
set -u
CASE="${1:-p5-group}"
SOLUTION="${2:-}"
REBUILD="${3:-}"
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../.." && pwd)"

docker info >/dev/null 2>&1 || { echo "Docker не запущен"; exit 2; }

IMAGE="ai-track-runner"
if [ "$REBUILD" = "--rebuild" ] || ! docker image inspect "$IMAGE" >/dev/null 2>&1; then
  echo "Собираю образ $IMAGE (один раз, нужна сеть)..."
  ( cd "$REPO" && docker build -q -t "$IMAGE" -f ai-track/testbench/Dockerfile . ) || exit 1
fi

CMD="python ai-track/rehearsal/run.py --case $CASE --workdir /tmp/reh"
[ -n "$SOLUTION" ] && CMD="$CMD --solution $SOLUTION"
CMD="$CMD; echo '--- summary ---'; cat /tmp/reh/rehearsal-summary.json"

docker run --rm -v "$REPO:/w" -w /w "$IMAGE" bash -lc "$CMD"
