param(
    [string]$Case = "p5-group",
    [string]$Solution = "",
    [switch]$Rebuild
)

# Полный офлайн-прогон AI-цикла в Linux-контейнере (замена удалённому серверу).
# Требует запущенный Docker Desktop. Первый запуск собирает образ ai-track-runner.
# Важно: stderr docker не должен считаться ошибкой PowerShell, поэтому Continue.

$ErrorActionPreference = "Continue"
$repo = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$mount = $repo.Replace('\', '/')
Write-Host "Репозиторий: $repo"

docker info --format "{{.ServerVersion}}" *> $null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Docker Desktop не запущен. Запустите его и повторите." -ForegroundColor Yellow
    exit 2
}

$image = "ai-track-runner"
docker image inspect $image --format "{{.Id}}" *> $null
$missing = ($LASTEXITCODE -ne 0)

if ($Rebuild -or $missing) {
    Write-Host "Собираю образ $image (один раз, нужна сеть)..."
    Push-Location $repo
    docker build -q -t $image -f ai-track/testbench/Dockerfile .
    $buildCode = $LASTEXITCODE
    Pop-Location
    if ($buildCode -ne 0) { Write-Host "Сборка образа не удалась" -ForegroundColor Red; exit 1 }
}

$cmd = "python ai-track/rehearsal/run.py --case $Case --workdir /tmp/reh"
if ($Solution -ne "") { $cmd = "$cmd --solution $Solution" }
$cmd = "$cmd; echo '--- summary ---'; cat /tmp/reh/rehearsal-summary.json"

Write-Host "Запуск в контейнере ($image)..."
docker run --rm -v "${mount}:/w" -w /w $image bash -lc $cmd
exit $LASTEXITCODE
