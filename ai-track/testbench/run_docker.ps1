param(
    [string]$Case = "p5-group",
    [string]$Solution = ""
)

# Полный офлайн-прогон AI-цикла в Linux-контейнере (замена удалённого сервера).
# Требует запущенный Docker Desktop. Сеть нужна только на первый pip install.

$ErrorActionPreference = "Stop"
$repo = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
Write-Host "Репозиторий: $repo"
Write-Host "Docker: проверяю демон..."
docker info --format "{{.ServerVersion}}" | Out-Null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Docker Desktop не запущен. Запустите его и повторите." -ForegroundColor Yellow
    exit 2
}

$cmd = "pip install -q -r ai-track/requirements.txt && python ai-track/rehearsal/run.py --case $Case --workdir /tmp/reh"
if ($Solution -ne "") { $cmd = "$cmd --solution $Solution" }
$cmd = "$cmd; echo '--- summary ---'; cat /tmp/reh/rehearsal-summary.json"

Write-Host "Запуск в python:3.12-slim (первый раз скачает образ и зависимости)..."
docker run --rm -v "${repo}:/w" -w /w python:3.12-slim bash -lc $cmd
exit $LASTEXITCODE
