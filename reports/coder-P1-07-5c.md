# P1-07-5c — отчёт кодера B1 (DeepSeek Flash): кросс-ОС детерминированность PNG (sha teacher на Linux CI)

Роль: кодер B1. Задача `P1-07-5c` (CI упал на Linux: `practice_kit export` — `notebook_sha256` сборки на
Linux `2b5f2103…` ≠ канон/ревью `713b2f86…`). База — `1a4a1724` (CI: ipython в зависимостях; перед ним
`4fb8813e` тестер, `b4cf4bb0` — мой 5a). Не push.

## Диагноз (подтверждён в docker)

- Сборка на Windows 3.13 / `.venv-tests` и в docker `python:3.12-slim` (pip: numpy 2.5.5, pandas 3.1.1,
  scipy 1.18.1, matplotlib 3.10.9, ipython 9.19.1) различались **только байтами `image/png`** (5 ячеек).
  Декодированные пиксели и даже распакованные scanline-байты (IDAT после `zlib.decompress`) идентичны —
  различие в zlib-потоке PNG.
- **Pillow-перекодировки (как в задании) оказалось недостаточно:** после неё в docker sha стал
  `d72196daf38a7089468baf83ccf1ef26da21ef90a10e3a22229986e8e7dba9d9`, на Windows — `31b6e6c5…` — снова
  разные. Причина: Pillow 13.0.0 на Windows и Linux даёт одинаковые фильтры scanline (сырые данные
  совпадают), но **свой zlib-поток различается** (IDAT одной картинки: Windows 42473 байт, Linux 48032).
  `zlib.ZLIB_RUNTIME_VERSION` в обоих окружениях 1.3.1; `zlib.compress(raw, 6)` на одних и тех же
  scanline-данных даёт одинаковые байты на обеих ОС (42982 байта, sha совпал).

## Что сделано (`practice-kit/kit/build.py`)

1. `_figure_png`: после `fig.savefig(buf, format="png", dpi=dpi)` — перекодировка через Pillow
   (`Image.open(io.BytesIO(raw))` → `img.save(out, format="PNG")`), импорт Pillow в `try` (нет Pillow /
   сбой — остаются байты matplotlib, сборка не ломается).
2. Дополнительно `_png_repack(png)` (новая функция): PNG после Pillow → чанки разбираются, IDAT
   `zlib.decompress` → `zlib.compress(raw, 6)` → чанк IDAT пересобирается (CRC `zlib.crc32`), IHDR/
   IEND/прочие не меняются. Это убирает платформенную разницу zlib-потока Pillow; `zlib.compress`
   одинаков на Windows и Linux (1.3.1). Если перепаковка упадёт — остаются байты после Pillow
   (`except Exception: pass`), сборка не ломается.
   Итог: PNG = Pillow-пиксели/фильтры + детерминированный zlib-поток Python-zlib.

## Проверка в docker (обязательная)

- Docker-скрипт `.course-tools/work/p107linux_build.sh` (pip install тех же версий; сборка в
  `/work/.course-tools/work/p107linux`) — **sha Linux = sha Windows-канона**:
  `45050f5c85ac4e018e319ffa28378cb0dc3a0e36e31f07faf7d2c872c087c659`
  (лог: `.course-tools/work/p107/linux5c.log`; сам скрипт с CRLF-переводами строк и heredoc даёт
  предупреждение bash после печати sha — сборка при этом успешна; для чистой проверки тот же скрипт
  переведён в LF в `.course-tools/work/p107/p107linux_build_lf.sh`).
- `python:3.12.16` в контейнере, Pillow 13.0.0, matplotlib 3.10.9 — те же версии, что в `.venv-tests`.
- sha Windows-канона (`w5c-canonical/practice.ipynb`) и Linux-сборки (`p107linux/practice.ipynb`)
  совпали побайтно; `numbers.json` sha и `student` sha не менялись.

## Каноническая пересборка (Windows, `.venv-tests`)

`python -m practice_kit build p1-clt-delta-ecom --out .course-tools/work/p107/w5c-canonical --reviewer
«<прежний reviewer>; P1-07-5c: PNG через Pillow — одинаковый sha на Windows и Linux»` →
`OK … ячеек 67, чисел 90, сид 5101`.

| | было (5a) | стало (5c) |
|---|---|---|
| teacher sha | `713b2f861310f759598f55c5c3ebce7c47832ddc6b9ff26dfea3e150b636f140` | **`45050f5c85ac4e018e319ffa28378cb0dc3a0e36e31f07faf7d2c872c087c659`** |
| numbers sha | `60655204568f32723ede747e1122f8c5327bfeeda29913016d67833960cd56e9` | **не изменился** |
| student sha | `a8a39744ba0770b597333c51f936d5fe9a7b3c47f93ff2fe8108a2eb2f2c667c` | **не изменился** |
| ячеек / чисел | 67 / 90 | 67 / 90 |

- `practice-kit/reviews/p1-clt-delta-ecom@1.json`: `notebook_sha256` → `45050f5c…`, `reviewer` +=
  `; P1-07-5c: PNG через Pillow — одинаковый sha на Windows и Linux` (CRLF сохранён).
- `tests/p1_02_baseline.py`: `CANONICAL_TEACHER_NB_SHA256` → `45050f5c…`; `CANONICAL_NUMBERS_SHA256`
  (`60655204…`) и `CANONICAL_STUDENT_NB_SHA256` (`a8a39744…`) не менялись; docstring → P1-07-5c
  (67 ячеек, Pillow + zlib-перепаковка IDAT).
- сырые значения чисел не менялись — только байты PNG в `practice.ipynb`.

## Прогоны (после коммита)

- `pytest tests/test_P1_07_kit.py tests/test_P1_07_teacher.py tests/test_P1_07_case.py
  tests/test_P1_07_lecture.py tests/test_ENV34c_p1.py tests/test_P1_05_case.py tests/test_P1_05_teacher.py
  tests/test_P1_02_kit_seed.py -q` → **62 passed in 107.46s** (дерево после commit'а чистое).
- `python -m practice_kit validate practice-kit/skeletons/p1-clt-delta --strict` → OK (0/0).

## Файлы коммита

`practice-kit/kit/build.py` (`_figure_png` + `_png_repack`),
`practice-kit/reviews/p1-clt-delta-ecom@1.json`, `tests/p1_02_baseline.py`,
`reports/coder-P1-07-5c.md`.
