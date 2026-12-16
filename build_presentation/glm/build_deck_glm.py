"""Сборка минималистичной презентации к лекции 02 (GLM-01).

Запуск (нужен python-pptx и Pillow):
    python build_deck_glm.py            # собрать lecture02_presentation.pptx
    python build_deck_glm.py --pdf      # собрать и экспортировать PDF через PowerPoint (Windows)

Все числа — из выводов ячеек лекции 02; все картинки — из build_presentation/service_figs и assets.
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from deck_lib import Deck  # noqa: E402
import slides_part1  # noqa: E402
import slides_part2  # noqa: E402

SECTIONS = [
    ("1", "Идеальное тестирование и рандомизация"),
    ("2", "Пайплайн тестирования гипотез"),
    ("3", "Виды тестов"),
    ("4", "Гипотезы и метрики"),
    ("5", "Ошибки, мощность и MDE"),
    ("6", "Статистические критерии"),
    ("7", "Проверка критерия"),
    ("8", "Проблемы тестов"),
    ("9", "Итоги и самопроверка"),
]

PPTX = HERE / "lecture02_presentation.pptx"
PDF = HERE / "lecture02_presentation.pdf"


def build():
    d = Deck(SECTIONS)
    slides_part1.build(d)
    slides_part2.build(d)
    d.save(PPTX)
    print(f"Собрано слайдов: {d.n} -> {PPTX}")
    return d.n


def export_pdf():
    """Экспорт через PowerPoint COM (SaveAs ppSaveAsPDF = 32)."""
    ps = f"""
$ErrorActionPreference = 'Stop'
$app = New-Object -ComObject PowerPoint.Application
$pres = $app.Presentations.Open('{PPTX}', $true, $false, $false)   # ReadOnly, WithoutWindow
$pres.SaveAs('{PDF}', 32)
$pres.Close()
$app.Quit()
Write-Output 'PDF ready'
"""
    last = None
    for shell in ("pwsh", "powershell"):
        try:
            last = subprocess.run([shell, "-NoProfile", "-Command", ps], capture_output=True, text=True)
        except FileNotFoundError:
            continue
        sys.stdout.write(last.stdout)
        sys.stderr.write(last.stderr)
        if last.returncode == 0:
            break
    if last is None or last.returncode != 0:
        raise SystemExit("Экспорт PDF не удался: нужен PowerPoint и pwsh/powershell; либо экспортируйте вручную")
    print(f"PDF: {PDF}")


if __name__ == "__main__":
    build()
    if "--pdf" in sys.argv:
        export_pdf()
