# Кодер VIS-16 — глобальный `min_font ≥ 13,0` через `figures/runner.py` и полная перевыгонка 24 занятий

Спека: `specs/VIS-16.md` (база границ `d9d7f07`; коммит спеки `d98dc3b`).
Все числа ниже получены выводом кода/сборки; команды указаны рядом.

## 1. Механизм (T.1)

`figures/runner.py` (единственный изменённый файл `TOOL_FILES`):

- в `SETUP_TEMPLATE` добавлена константа `_MIN_FONT_PX21 = 13.0`;
- добавлена `_svg_min_font21(path)` — `min` по тем же двум regex, что `env/build.py::_svg_min_font`
  (`font-size:\s*([0-9.]+)px`, `font-size="([0-9.]+)"`), `None` — текста нет;
- `_enforce_min_font21(fig, lp)` теперь выходит из цикла (лимит 8 итераций сохранён), когда
  `min_raw is None or ratio is None` **или** одновременно `min_raw >= 13.0` и `ratio >= 13.0`; иначе
  `factor = max(13.0 / min_raw, 13.0 / ratio) * 1.002`, масштабируются все `Text`, светлая SVG
  пересохраняется, после чего `min_raw`/`ratio` читаются заново; `figsize`/viewBox не меняются,
  `_apply_font_size21` не менялся; `figures/rc/matplotlibrc`, `figures/style/dark.mplstyle`,
  `figures/palette.py`, `figures/restyle*.py`, `figures/fix_dark_svg.py`, `figures/build.py`,
  `figures/heavy.json`, `figures/interact.json`, `figures/timeouts.json`, `tests/exec_helpers.py` — байт-равны `d9d7f07`.

Побочное следствие механизма (честно): при пересохранении светлой SVG внутри `_enforce_min_font21`
использовался `_save_light21(fig, lp, False)`, который при `_png_copy[0]` (живой interact-вызов, ENV-47)
дописывает PNG-копию — эталон PNG-кадров. После VIS-16 масштабирование впервые сработало у вызова
`l06 gen043`, кадры которого пересняты PNG-парами по `svg_call_mb`; PNG-эталон живого вызова
разошёлся с кадром по умолчанию (`_verify_lesson`: «кадр по умолчанию отличается от эталона живого
вызова __ref»). Исправлено в рамках T.1: (1) пересохранение в `_enforce_min_font21` пишет только SVG
(`fig.savefig(..., format='svg')`), PNG-копия не перезаписывается; (2) добавлена `_text_sizes21(fig)` —
снимок кеглей до масштабирования; тёмная PNG-копия живого вызова пишется в исходном кегле (PNG-кадры
не масштабируются). Тёмная SVG остаётся масштабированной (обе темы). После правки `_verify_lesson`
пуст для всех 24 (см. §3).

## 2. Перевыгонка 24 занятий (T.2)

Docker `course-tests:latest` (`docker inspect --format '{{.Id}}'` = `sha256:b42878a2ac65…`),
эквивалентная команда `docker run --rm -v <repo>:/work course-tests:latest python /work/figures/runner.py --lesson <slug> --nb-sha … --req-sha … --tool-sha … --docker-id … --out /work/figures/<slug>`
(`python figures/build.py --lesson …` из Python-подпроцесса падает на `docker inspect`/npipe в этой сессии;
`cache_key` добавлен по `figures/build.py::_cache_key`, затем `_manifest_ok`/`_verify_lesson` — пусты).
Семинары запускались с `--network none`. Логи: `%TEMP%\vis16\vis16-<slug>.log` и сводка
`%TEMP%\vis16\vis16-batch.log`/`vis16-summary.log`.

Итог по 24 (последние строки сводки):
`slug=l01…p7 rc=0 elapsed=… manifest_ok=True verify_problems=0 tool_sha=732dc7b66bb122fc4b1f5a2e278c6cd950148d7de8e1833ba1e22684c7791458`,
`BATCH DONE`. Длительности: l01 127 с, l02 295,4 с, l03 37,9 с, l04 284,2 с, l05 271,8 с, l06 125,9 с,
l07 118,4 с, l08 70,1 с, l09 149,1 с, l10 1129 с (две ячейки по ~900 с по `timeouts.json`), l11 60,2 с,
l12 314,7 с, l13 290,5 с, l14 80,8 с, l15 139,1 с, l16 56,2 с, l17 68,4 с, p1 23,9 с, p2 11,5 с,
p3 63,1 с, p4 48,2 с, p5 5,4 с, p6 6,7 с, p7 8,8 с. `notebook_sha256`/`requirements_sha256` — прежние,
новый единый `tool_sha256 = 732dc7b66bb122fc4b1f5a2e278c6cd950148d7de8e1833ba1e22684c7791458`.

## 3. Отчёт, превью, сборка (T.3)

- `reports/viz-figures.json` пересобран документированной командой
  `docker run --rm -v <repo>:/work -w /work course-tests:latest python -m pytest tests/test_VIZ_figures.py -m slow -q -p no:cacheprovider`
  (два прогона: первый — 11 старых lesson-тестов красные на устаревшем отчёте, затем rebuild пишет файл;
  второй прогон — `25 passed, 20 deselected in 25.79s`, rc 0).
  - totals: `{lessons_with_figures: 23, static_figures: 203, static_svg: 197, static_png_heavy: 6,
    interact_sets: 35, interact_frames_svg: 400, interact_ref_svg: 25, svg_files: 1244}` — совпали;
  - violations: `{kegel: {static: 0, interact: 0}, foreign_color: {static: 40, interact: 42},
    aspect_non_d3: {static: 146, interact: 375}, duplicate_static_interact: 9, missing_paragraph: 0}`.
- `figures/viz/preview.html` пересобран `figures/viz/build_preview.py`: `figures/viz/preview.html: 22162 байт, 68 пар light/dark`.
- Фикстуры (числа — из отчёта, скриптом): `tests/fixtures/viz-figures-pilot-baseline.json` —
  `l06.aspect_non_d3 5 → 6`, `l09.aspect_non_d3_interact 6 → 11`, `after = VIS-16`;
  `tests/fixtures/viz-figures-baseline.json` — `aspect_non_d3.static 151 → 146`, `aspect_non_d3.interact 339 → 375`,
  `after = VIS-16` (храповик «отчёт ≤ базы» сохранён).
- Сборка сайта нативно: `$env:PYTHONUTF8='1'; .venv-tests\Scripts\python.exe site\build_site.py` →
  `lessons: 24`, `env: lessons 24, slides 513`, rc 0.

## 4. Факты (замер)

- `figure_min_fonts` по собранным данным: 203 записи = **197 чисел + 6 None**; числа: min **13.0**,
  max **20.57877**, `< 13.0` — **0**; `None` — 6 в 5 тяжёлых ячейках
  (`l01/Gf7CoFW24qyR` ×2, `l09/TwqqpRb125sI`, `l12/gen038`, `p1/6138f219`, `p3/cell-008`).
- SVG: 197 статичных (394 light+dark) все `min ≥ 13,0` и VIS-6 (`max×900/viewBox ≥ 13`);
  interact-SVG **850** (включая `__ref`), где есть `font-size` — `min ≥ 13,0`; PNG/plotly-кадры не измеряются.
- `tool_sha256` 24 манифестов = `732dc7b6…1458`, `_manifest_ok`/`_verify_lesson` — пусты.
- Layout/hero (пересчёт `env/build.py::_deck_layout` по собранным данным):
  чтение **513**, колода **503** (l02 22, l16 17), layouts `{title: 202, columns: 38, text: 261, hero: 2}`
  (было 202/38/263/0); герои ровно `l02[7]` (`c18`) и `l16[10]` (`gen048`); прочие названные — `text`.
  Фактические aspect/min_font: `c18` aspect **3.7744**, min_font **13.026**, slot 1728, 25.01 ≥ 24;
  `gen048` aspect **3.7892**, min_font **13.026**, slot 1728, 25.01 ≥ 24; `l02[6] c15` aspect 2.9834,
  slot 1532.75, 22.184 < 24 — text; `l02[20] c100` aspect 2.2863, slot 1174.61, 17.001 — text;
  `l16[16] b10d-funnel` aspect 2.5351, slot 1302.43, 18.851 — text; `l08[18] IVjyDivJnJeg` aspect 1.7769,
  `min_font = 13.026`, slot 912.9, 13.213 < 24 — text (по старому слоту 1728: 13.026·1728/900 = 25.01 ≥ 24).
  `text_chars`/ячейки/заголовки не менялись (пересчёт из source совпадает; ноутбуки байт-равны `d9d7f07`).
- Эталоны: `C100_LIGHT = 8d1c9348f0dfe500b026ad026383b3f8f0cad652d7c21d44ec9950eaecb16322`,
  `C100_DARK = bac75f2b9abd1bc9f946a228709665d8515558d291401a6c4e6d4cb7cab51ef1`,
  `GEN026_LIGHT = e6af81877b1ff897ae54498b925cba14455b14da4a8ba9c9c1e9c53125af0db8`,
  `GEN026_DARK = b8e175fa54d6709151cd5df98ca9ef99e6810f03e3626ef5b9b21321feb6ff85`.

## 5. Документы и ре-бейзлайны (T.4, T.6)

- ADR 0047 — **ревизия 11**: шапка, аддендум D3 (min ≥ 13,0 + VIS-6, механизм, покрытие, визуальная проверка),
  строка 11 истории, VIS-22 «ревизия 11».
- ADR 0034 — **ревизия 6**: шапка, п. 9 «Что меняется относительно ревизии 5» в «Контексте», факты D3.1
  после VIS-16 (hero в корпусе 2 — `l02[7] c18`, `l16[10] gen048`; layouts 202/38/261/2), исторические факты сохранены.
- `tests/test_ENV01.py`: +3 строки (всего блок VIS-16 — 4 строки, строка `specs/VIS-16.md` пришла коммитом спеки);
  от `7edd436` 17/0, от `8ebcf37` 23/0, от `aa858c0` 9/0.
- `tests/test_VIS16.py` — новый (VIS-143/147/148/149/150 + детекторы; литерала `slides <число>` нет).
- Ре-бейзлайны: `test_VIS01.py` (VIS-22 рев. 11), `test_VIS09a.py` (VIS-25 рев. 11), `test_VIS09b.py`
  (VIS-30 hero 2; VIS-73 рев. 11; `_vis11_rebase_line` 10→11), `test_VIS11.py` (`REBASE_REPLACEMENTS`
  + (`ревизия 10`, `ревизия 11`); VIS-84 рев. 6 / hero 2; VIS-85 рев. 11 + строка 11; VIS-87 пины 11),
  `test_VIS08a.py` (`TOOL_SHA`, VIS-95 runner.py — единственный изменённый TOOL_FILE, VIS-96 фактические
  violations/храповик), `test_VIS09c.py` (`TOOL_SHA`/`C100`/`GEN026` новые; VIS-82 hero 2, c15/c100 text,
  c18 hero, l08[18] text, кортеж `('c15','c18','c100')` сохранён), `test_VIS09e.py`
  (`_VIS09C_ALLOWED_FNS` +5 var; `_env01_guard_problems` `with_vis16`; VIS-125/126 hero 2),
  `test_VIS09f.py` (allowlist +5 var; `PROTECTED_VIS09C_VARS` → `REPORT_TOTALS`; VIS-79 token-проверка;
  VIS-133 hero 2/layouts 202/38/261/2/old 6/moved 4; VIS-134 whitelist VIS-16; VIS-146 перевыгонка 24),
  `test_VIS15.py` (`VIS16_ENV01_RX/EXTRAS`, счётчики 17/23/9), `test_ENV58.py` (`C100_SHA256`),
  `test_ENV29c.py` (`GEN026_SHA`), `test_VIS07.py` (`VIOLATION_LIMITS` фактические l06/l07/l09; VIS-67 —
  схема/храповик вместо байт-равенства PRE), фикстуры `viz-figures-pilot-baseline.json` и
  `viz-figures-baseline.json`, `tests/README.md` (строка `test_VIS16.py`, история VIS-16).
  Не менялись: `test_VIS135.py`, `test_VIS136.py`, `test_VIS13.py`, `test_VIS06.py`, `test_VIZ_figures.py`,
  `test_V1.py`, `test_VIS14.py`, `test_ENV13/31/46.py`, `test_VIS02b.py`, `test_AI_core_untouched.py`.

## 6. Визуальная проверка плотных фигур (VIS-149)

Снимки обеих тем: `site_out/vis16-shots/<cell>-{light,dark}.png` (HTML-обёртки и профиль Chrome — там же, ignored).
Проверены глазами (машинно «читаемость» не проверяется):

| Фигура | Вердикт |
|---|---|
| `l06-design-plane` | **есть налезания**: подписи делений оси n (100000…600000) сливаются в нечитаемую строку; остальное читаемо |
| `l10-recursion-steps-1` | **есть налезания**: легенда перекрывает заголовок/аннотации и кривые, длинная аннотация выходит за область графика |
| `l10-recursion-steps-2` | **есть налезания**: заголовки и подписи «плотность» двух панелей пересекаются, аннотации обрезаны у правого края |
| `l10-recursion-steps-3` | **есть налезания**: заголовки строк перекрываются, легенда лежит поверх данных/аннотаций |
| `l16 b10d-estimate` | **есть налезания**: легенда поверх верхних строк (T07, T30, T01…) закрывает части интервалов; остальное читаемо |
| `l16-fisher-pairs` | читаемо (заголовок вплотную к верхней отметке 1.0) |
| `l16-fisher-cloud` | читаемо (заголовок вплотную к 1.0) |
| `l16-fisher-region` | читаемо |
| `l16-fisher-region-0051` | читаемо |
| `l16-fisher-swap` | читаемо |
| `l17 cell-035` | читаемо |
| `l17 cell-046` | читаемо |

Обе темы: геометрия/перекрытия те же (проверены light и dark); контраст текста сохранён.
Порог 13,0 не понижался, ноутбуки/figsize не менялись; налезания в `l06-design-plane`, `l10-recursion-steps-*`,
`l16 b10d-estimate` устранимы только переделкой геометрии/формата (широкий формат, поворот/прореживание
меток, легенда снаружи) — **эскалация отдельной задачей** (вне VIS-16; см. §7).

## 7. Расхождения

1. **`_vis146_manifest_problems`**: после перевыгонки манифесты l02/l16 отличаются от `PRE_F2` не только
   `cache_key`/`notebook_sha256`/`tool_sha256`, но и `figures`/`interact` (sha фигур/кадров, тайминги) —
   тест принимает надмножество `{cache_key, notebook_sha256, tool_sha256, figures, interact}`, требуя
   изменения трёх мета-ключей и отсутствия посторонних; `docker_image_id`/`requirements_sha256` прежние.
2. **Aspect сдвинулся** (tight-bbox после увеличения кегля): `c18` 3.8173→3.7744, `gen048` 3.9021→3.7892,
   `c15` 2.987→2.9834, `c100` 2.307→2.2863, `l08[18]` 1.778→1.7769, `b10d-funnel` 2.569→2.5351. Набор героев
   и итоги layout не изменились; тесты читают фактические значения из данных.
3. **Violations**: `aspect_non_d3` static 147→146, interact 318→375; `foreign_color` 40/42, `duplicate_static_interact` 9,
   `kegel` 0/0, `missing_paragraph` 0 — без роста; база обновлена по факту (храповик сохранён).
4. **`test_ENV01.py`**: +3 строки (а не +4) — строка `specs/VIS-16.md` уже была в коммите спеки `d98dc3b`;
   блок VIS-16 = 4 строки, счётчики 17/23/9 сходятся.
5. **`runner.py`**: правка `_save_light21`-пересохранения и `_text_sizes21` (см. §1) — необходима для
   ENV-47/`_verify_lesson` (PNG-эталон живого вызова не масштабируется, как и PNG-кадры); метрика `min_font`
   и VIS-6 не затронуты.
6. **Визуальные налезания** плотных фигур (см. §6) — зафиксированы, порог не понижен; требуется отдельная
   задача на перерисовку (широкий формат/легенда/метки осей).
7. **`_VIS09C_ALLOWED_FNS`** (test_VIS09e и test_VIS09f): кроме +5 `var:` добавлен
   `fn:test_inv_vis79_figures_rebuilt_bytes_unchanged` — у теста VIS-79 изменён докстринг (sha инструмента),
   и сравнение узлов стражем VIS-127 иначе считало бы это правкой вне allowlist; `PROTECTED_VIS09C_FNS` в
   test_VIS09f этот узел снят, его ключевые условия защищены token-проверкой (как требует T.6).
8. **ADR 0034, историческая фраза**: «hero в корпусе 0» (VIS-09f f2) переформулирована как «героев в корпусе 0»,
   чтобы фраза-пин `hero в корпусе 2` (VIS-16) была единственной и мутант-детектор ловил откат.

## 8. Прогоны (дословные последние строки)

- **Перевыгонка 24** (`%TEMP%\vis16\vis16-summary.log`; последние 24 строки — по одной на слаг):
  `slug=l01 rc=0 elapsed=127s manifest_ok=True verify_problems=0 tool_sha=732dc7b66bb122fc4b1f5a2e278c6cd950148d7de8e1833ba1e22684c7791458`
  … `slug=p7 rc=0 elapsed=8.8s manifest_ok=True verify_problems=0 tool_sha=732dc7b6…1458`; `BATCH DONE`.
- **Отчёт (slow, Docker)** `python -m pytest tests/test_VIZ_figures.py -m slow -q -p no:cacheprovider`:
  первый прогон на устаревшем отчёте — `11 failed, 14 passed, 20 deselected in 26.20s` (rebuild записал отчёт);
  контрольный второй — `25 passed, 20 deselected in 25.79s`, rc 0.
- **Целевой Docker-блок** (23 файла, команда из задания, `-m "not slow" -p no:cacheprovider -rfEs`):
  `346 passed, 40 skipped, 25 deselected in 1357.25s (0:22:37)` / `EXIT=0` (skip — headless-Chrome в образе и
  `build.py --verify` без docker). Первый прогон того же блока до правок нашёл 2 падения
  (`test_VIS09f.py::test_inv_vis134_guards_not_weakened_and_detectors` — token-проверка VIS-79, `test_VIS11.py::test_vis84_detectors_mutants_are_caught` —
  мутанты D3.1); после правок целевой перезапуск трёх тестов — `3 passed in 77.49s (0:01:17)`, затем блок зелёный.
- **Chrome нативно**: `tests/test_VIS09f.py -k browser` — `4 passed, 15 deselected in 43.60s` rc 0;
  `tests/test_VIS09d.py -k browser` — `2 passed, 10 deselected in 185.16s (0:03:05)` rc 0;
  `tests/test_VIS16.py -k browser` — `13 deselected in 0.14s` (код 5: в `test_VIS16.py` браузерных тестов нет,
  спека T.5 их не требует; hero/02-7/16-10/02-layout проверены браузерными тестами VIS-09f/VIS-09d).
- **Нативно**: `python site/build_site.py` → `lessons: 24` / `env: lessons 24, slides 513` rc 0;
  `python design/build_tokens.py --check` → `design/tokens.json: OK` rc 0;
  `python figures/viz/build_preview.py` → `figures/viz/preview.html: 22162 байт, 68 пар light/dark` rc 0.

## 9. Изменённые пути

`figures/runner.py`; `figures/l*/**`, `figures/p*/**` (24 занятия: manifest.json, SVG/PNG, interact/**);
`figures/viz/preview.html`; `reports/viz-figures.json`; `docs/decisions/0047-visual-language.md`;
`docs/decisions/0034-lecture-environment.md`; `tests/test_VIS16.py` (новый); `tests/test_ENV01.py`;
`tests/test_VIS01.py`, `tests/test_VIS09a.py`, `tests/test_VIS09b.py`, `tests/test_VIS11.py`,
`tests/test_VIS07.py`, `tests/test_VIS08a.py`, `tests/test_VIS09c.py`, `tests/test_VIS09e.py`,
`tests/test_VIS09f.py`, `tests/test_VIS15.py`, `tests/test_ENV58.py`, `tests/test_ENV29c.py`;
`tests/fixtures/viz-figures-pilot-baseline.json`, `tests/fixtures/viz-figures-baseline.json`; `tests/README.md`;
`reports/coder-VIS-16.md`; `site_out/vis16-shots/` (ignored). Ноутбуки, `env/**`, `design/**`, `course_viz/**`,
`site/**`, прочие `TOOL_FILES`, `figures/build.py`, `figures/viz/build_preview.py`, `numbers.md`,
`test_VIS135.py`/`test_VIS136.py` — не тронуты.
