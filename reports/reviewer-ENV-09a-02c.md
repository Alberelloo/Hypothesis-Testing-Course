# ENV-09a и ENV-02c — отчёт ревьюера

**Дата:** 2026-12-10 · **HEAD:** `7b7fb84` (ENV-09a) · **ENV-02c:** `527e874` (ancestor) ·
**Ветка:** `autonomous-merged`. Ревью по указанным коммитам и на текущем HEAD; отчётам кодера не доверял —
все ключевые утверждения перепроверены независимо (git diff по ключам JSON, мутация манифеста, прогоны Docker).

## Вердикты

| Блок | Вердикт |
|---|---|
| ENV-09a (пилот фигур, л06) | **PASS** |
| ENV-02c (офлайн-пакет) | **PASS** |

## 1. ENV-09a — PASS

Проверено машинно (логи ниже — в `.pytest-temp/review_*.py`, результаты воспроизводимы):

1. **Сборка падает при расхождении sha256.** `python site/build_site.py` → rc 0
   (`lessons: 24`, `env: lessons 24, slides 493`). Подмена `notebook_sha256` в
   `figures/l06/manifest.json` на 64 нуля → rc **1**, в stderr `BuildError`, сообщение содержит
   `figures/l06/manifest.json`, `--lesson 6`. Манифест восстановлен (`a257316c…`). ENV-34 подтверждён
   end-to-end, а не только pytest-тестом.
2. **Фигуры из артефакта, пары полны.** В `figures/l06/` 7 `-light.svg` + 7 `-dark.svg`; в манифесте
   7 записей, для каждой `light`/`dark` файл существует и sha256 совпадает с манифестом; `notebook_sha256`
   манифеста равен фактическому sha256 ноутбука (`a257316c…`). В тёмных SVG нет `#000000`, фон прозрачный
   (все 7) — ENV-62 по структуре.
3. **Повторный запуск — cache hit.** `python figures/build.py --lesson 06` → `l06: cache hit (7 figures,
   key bf0e17362fb8…) — прогон пропущен`. Прогон не перезапускается; ключ совпадает с манифестом.
4. **Ноутбук л06 изменён только в `outputs` и строке `SEED`.** Сравнение JSON по ключам
   `8d6267a` vs HEAD: 80 ячеек в обоих. Различия только: строка `SEED = 2026` в первой code-ячейке
   (в BASE её нет) и `outputs` 6 ячеек (`viz_expectation`, `QliO3mPOXe0v`, `RVDWY0RnnLCP`,
   `Mj9q78_oqbe3`, `Gc_niXtqCy2M`, `gen040`). `source` (кроме строки SEED), `metadata`, `id`,
   `cell_type`, `execution_count`, порядок — равны. Markdown не менялся. (7-я фигурная ячейка
   `b11-weekly` имеет байтово равные outputs — согласуется с «1 из 7 PNG совпал» в отчёте кодера.)
5. **Числа markdown = выводы.** `test_env_33_markdown_numbers_confirmed` зелёный (в быстром наборе);
   `ALLOWED_06` — 24 токена (параметры сценария, производные «млн ₽», номера занятий/минут).

**Тесты (Docker `course-tests:latest`):** быстрый набор ENV-01/06/07/09/10/11 `-m "not slow"` —
**60 passed, 1 deselected**; slow ENV-09 (`-m slow`, два независимых прогона) — **1 passed** (28,76 с).

## 2. ENV-02c — PASS

1. **Пины ядра согласованы с тестами.** `env/requirements-kernel.txt` ≡ `tests/requirements-tests.txt`:
   141 пакет, множества и версии равны (расхождений 0); ключевые `jupyter_server 2.21.2`,
   `ipykernel 7.4.0`, `ipywidgets 8.1.9`. Внешних URL/index-директив в файле нет.
2. **Манифест офлайн-пакета: sha256 каждого колеса сходится.** `dist/lectorium-offline-20261210/`:
   143 колеса, все на месте, 0 расхождений sha256; `manifest.json` sha256 =
   `90FCC8DAA05C15BE3D6D8676A79B42C8B5FE1336683F3BC54FF22BD8DECE53E6` (совпадает с отчётом кодера).
3. **`dist/` в `.gitignore`** (строка 13), рядом `figures/*/run-outputs.json`, `figures/rc/fontlist-*.json`.
4. **Нет внешних доменов в бандле.** Скан `site_build/env` (html/css/js) — 0 вхождений `http(s)://` /
   `//` в ассетах и `url(...)`.
5. **`serve.py --no-browser --no-static`.** `test_ENV10_serve_starts_without_static` (slow) зелёный:
   `LECTORIUM_READY`, `/api/status` → 200, `ip == 127.0.0.1`, без статического сервера.

**Тесты:** `pytest tests/test_ENV02c.py` в Docker — **7 passed** (ENV-48 ×4, ENV-10 static ×2, ENV-10 serve).

## Дефекты

P1/P2 — **нет**. Расхождений между спекой/инвариантами и фактом не найдено.

## Регрессии

- `python site/build_site.py` → **rc 0**.
- Docker `-m "not slow"` (test_ENV01/06/07/09/10/11) → **60 passed**.
- Docker slow ENV-09 → **1 passed**; ENV-02c → **7 passed**.

## Границы коммитов

- `7b7fb84`: нет правок `site/build_site.py`, `ai-track/`, `env/serve.py`, `env/jupyter_config.py`,
  `tests/requirements-tests.txt`, README/PLAN занятий (часы), других ноутбуков (только л06). Изменены
  в рамках спеки ENV-09a: `env/build.py`, `env/css/app.css`, `env/js/render.js`, `figures/*`,
  `tests/test_ENV09.py`, `tests/test_ENV01.py` (ALLOWED_RX), `.gitignore`.
- `527e874`: нет правок `.ipynb`, `site/build_site.py`, `ai-track/`, `env/serve.py`, `env/jupyter_config.py`,
  README/PLAN занятий (часы), `tests/requirements-tests.txt`. Изменены: `env/requirements-kernel.txt` (новый),
  `env/scripts/build_offline.py` (новый), `env/README.md` (раздел), `tests/test_ENV02c.py` (новый),
  `tests/test_ENV01.py` (ALLOWED_RX), `.gitignore`, `reports/coder-ENV-02c.md`.

## Что не проверено машинно

- «Пара без сети» с физическим отключением адаптера — честно не изолируется в контейнере (офлайн-свойство
  подтверждено loopback-привязкой, `--no-index`, отсутствием внешних доменов; ручная процедура — в README).
- Визуальная читаемость тёмных фигур (скриншоты 7 фигур в двух темах) — структурно подтверждено
  (нет `#000000`, роли темы, прозрачный фон), но глазами ревьюером не пересматривалось.
- Совпадение sha256 PNG двух прогонов — отчёт кодера фиксирует 6/7 расходятся (инлайн-бэкенд); это
  ожидаемый ответ, не дефект; независимо не перепроверялось.
- Полный набор курса (24 ноутбука) не запускался — по бюджету; критерий пилота «остальные 23 ноутбука
  побайтно равны BASE» подтверждён git diff (изменён только `lecture.ipynb` л06).

## Что осталось для ENV-09b–e

- b: л01–л05 (ядро л03; л01 — глобальный legacy-ГСЧ; л02 ≈ 20 мин; 10 ячеек без id → `c<индекс>`).
- c: л07–л11 (ядро л07; л10 — plotly, SVG нет).
- d: л12–л17 (ядро л12/л15; л13 pymc отдельно; л16 10–15 мин; л17 19 фигур).
- e: П1–П7 (офлайн-кэш `kagglehub`), перевод тестов сохранённых выводов (R1–R5).
- Отдельно: ревизии ADR 0036 (порог веса после замера пилота), ADR 0028 (слой ENV-09 в правиле дрейфа),
  ADR 0027 (лимит `interact` в прогоне фигур), ссылка на ADR 0036 в CLAUDE.md §3.7.
