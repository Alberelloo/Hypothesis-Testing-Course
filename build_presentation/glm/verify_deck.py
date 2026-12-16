"""Программные проверки презентации GLM-01 (лекция 02).

Проверяет:
  1. число слайдов;
  2. заметки на каждом слайде с тремя обязательными частями «Сценарий / Ловушка / Переход»;
  3. число смысловых блоков на слайде (<= 3) — по именам фигур block:*;
  4. каждое число на слайдах и в заметках встречается в выводах/тексте ноутбука лекции;
  5. у каждой картинки есть строка «Источник: лекция 02»;
  6. если есть PDF — число страниц совпадает с числом слайдов, файл открывается.

Запуск: python verify_deck.py  (из каталога build_presentation/glm)
"""
import json
import re
import sys
import zlib
from pathlib import Path

from pptx import Presentation
from pptx.util import Emu

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NB = next((ROOT / "1. Дизайн и анализ экспериментов").glob("02.*/lecture.ipynb"))
PPTX = HERE / "lecture02_presentation.pptx"
PDF = HERE / "lecture02_presentation.pdf"

MAX_BLOCKS = 3
NOTE_PARTS = ("Сценарий:", "Ловушка:", "Переход:")


def norm_token(tok):
    t = tok.replace("\u00a0", " ").replace(" ", "").replace("_", "")
    if re.fullmatch(r"\d{1,3}(,\d{3})+", t):
        t = t.replace(",", "")
    if re.fullmatch(r"\d+\.0+", t):  # 2_500.0 в коде -> 2 500 в тексте
        t = t.split(".")[0]
    return t


# числа с разделителями (пробел/nbsp/подчёркивание как в Python-литералах 50_640), десятичной частью или экспонентой
NUM_RE = re.compile(r"\d+(?:[ \u00a0_]\d{3})*(?:[.,]\d+)*(?:e-?\d+)?")


def numbers_in(text):
    return {norm_token(m) for m in NUM_RE.findall(text)}


def notebook_numbers():
    nb = json.loads(NB.read_text(encoding="utf-8"))
    parts = []
    for cell in nb["cells"]:
        parts.append("".join(cell.get("source", [])))
        for out in cell.get("outputs", []):
            if "text" in out:
                parts.append("".join(out["text"]))
            data = out.get("data", {})
            if "text/plain" in data:
                parts.append("".join(data["text/plain"]))
    text = "\n".join(parts)
    nums = numbers_in(text)
    # варианты записи: "235,322" -> "235322"; "115 520" -> "115520"
    return nums, text


def slide_text(slide):
    chunks = []
    for shp in slide.shapes:
        if shp.has_text_frame:
            chunks.append(shp.text_frame.text)
        if getattr(shp, "has_table", False) and shp.has_table:
            for row in shp.table.rows:
                for cell in row.cells:
                    chunks.append(cell.text)
    return "\n".join(chunks)


def pdf_pages(data):
    """Число страниц: объекты могут лежать в сжатых объектных потоках — раскрываем zlib."""
    blob = data
    for m in re.finditer(rb"stream\r?\n", data):
        start = m.end()
        end = data.find(b"endstream", start)
        if end < 0:
            continue
        try:
            blob += b"\n" + zlib.decompress(data[start:end])
        except zlib.error:
            continue
    return len(re.findall(rb"/Type\s*/Page(?!s)", blob)), len(re.findall(rb"/Type\s*/Pages/Count\s+(\d+)", blob))


def main():
    ok = True
    prs = Presentation(str(PPTX))
    slides = list(prs.slides)
    print(f"Слайдов: {len(slides)}")

    nb_nums, nb_text = notebook_numbers()

    # 2–3: заметки и блоки
    for i, slide in enumerate(slides, 1):
        notes = slide.notes_slide.notes_text_frame.text if slide.has_notes_slide else ""
        missing = [p for p in NOTE_PARTS if p not in notes]
        if missing or len(notes) < 80:
            ok = False
            print(f"  [Заметки] слайд {i}: нет {missing}, длина {len(notes)}")
        names = {shp.name for shp in slide.shapes if shp.name.startswith("block:")}
        if len(names) > MAX_BLOCKS:
            ok = False
            print(f"  [Блоки] слайд {i}: {len(names)} смысловых блока ({sorted(names)})")
        # 5: источник у картинок
        pics = [shp for shp in slide.shapes if shp.shape_type == 13]
        src = [shp for shp in slide.shapes if shp.name == "source"]
        if pics:
            if not src or not src[0].text_frame.text.startswith("Источник: лекция 02"):
                ok = False
                print(f"  [Источник] слайд {i}: картинка без строки источника")

    # 4: числа
    problems = []
    for i, slide in enumerate(slides, 1):
        text = slide_text(slide) + "\n" + (slide.notes_slide.notes_text_frame.text if slide.has_notes_slide else "")
        for num in sorted(numbers_in(text)):
            if num not in nb_nums:
                problems.append((i, num))
    if problems:
        ok = False
        print("  [Числа] не найдены в ноутбуке:")
        for i, num in problems:
            ctx = [ln for ln in slide_text(slides[i - 1]).splitlines() if num in ln.replace("\u00a0", " ").replace(" ", "")]
            print(f"    слайд {i}: {num!r}  <- {ctx[0][:90] if ctx else '(в заметках)'}")
    else:
        print("Числа: все найдены в ноутбуке")

    # выход за пределы слайда
    W, H = prs.slide_width, prs.slide_height
    for i, slide in enumerate(slides, 1):
        for shp in slide.shapes:
            if shp.left < 0 or shp.top < 0 or shp.left + shp.width > W + Emu(1000) or shp.top + shp.height > H + Emu(1000):
                ok = False
                print(f"  [Границы] слайд {i}: фигура {shp.name} выходит за пределы слайда")

    # 6: PDF
    if PDF.exists():
        data = PDF.read_bytes()
        pages, count_decl = pdf_pages(data)
        counts = {int(c) for c in re.findall(rb"/Type\s*/Pages/Count\s+(\d+)", data)}
        print(f"PDF: {PDF.name}, страниц: {pages} (объявлено в дереве страниц: {sorted(counts)}), "
              f"заголовок ok: {data[:5] == b'%PDF-'}, EOF ok: {b'%%EOF' in data[-64:]}")
        if pages != len(slides) or len(slides) not in counts:
            ok = False
            print("  [PDF] число страниц не совпадает с числом слайдов")
    else:
        print("PDF: отсутствует (экспортируйте: python build_deck_glm.py --pdf)")

    print("ИТОГ:", "OK" if ok else "ЕСТЬ ПРОБЛЕМЫ")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
