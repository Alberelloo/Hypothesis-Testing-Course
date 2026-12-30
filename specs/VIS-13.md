> **Отменено ADR 0061** (P1-06: презентационный слой удалён).

# VIS-13 · Ре-бейзлайн стражей ENV-58 и VIS-09c после VIS-08a (без ослабления)

**Статус:** спека. **Трудоёмкость:** S. **Зависит от:** VIS-08a (закрыта, коммит `9cd68b7`).
**Зарегистрировано:** 2026-12-19. База — `autonomous-merged` (HEAD `9114b3f`).

## Зачем

VIS-08a (раскатка на 01/02/04/05) по факту изменила корпус л02: Т.3 сняла статичный дубль `c41`
(позиционные адреса сдвинулись `c77→c76`, `c101→c100`), Т.5 вынесла 2 base64-иллюстрации л02 в
`assets/`, Т.6 перекрасила FWER-ячейку (бывш. `c101`, теперь `c100`) — sha сменился. Два стража,
замораживавшие прежние факты, остались на старых ожиданиях и стали красными (6 тестов):
`tests/test_ENV58.py` (ENV-178 + ENV-58-2) и `tests/test_VIS09c.py` (VIS-79 ×2, VIS-82 ×1). Обе
правки — в границах VIS-08a были запрещены (эти файлы в «Не входит»), поэтому ре-бейзлайн выделен
в отдельную задачу. Задача — **ре-бейзлайн без ослабления**: каждая проверка сохраняется (и там,
где «base64 нет» — **ужесточается**), меняются только замороженные ожидания, чтобы снова совпадать
с фактом на диске; плюс новый контроль `tests/test_VIS13.py` («ожидания = фактам» + детекторы).

## Границы

**Разрешённые пути (правки только здесь):**
- `tests/test_ENV58.py` — ENV-178 (base64→ноль, иллюстрации→файлы), `OLD_CELLS`/`C101_SHA256`/`17→16`;
- `tests/test_VIS09c.py` — VIS-79 (`C101_*`→`C100_*`, `REPORT_TOTALS`, `static_figures 19→18`,
  refs/детектор `c101→c100`), VIS-82 (`c101→c100` в кортеже и докстрингах);
- `tests/test_VIS13.py` — **новый** (контроль «ожидания = фактам»; детекторы; VIS-105…107);
- `tests/test_ENV01.py` — только +4 строки в `ALLOWED_RX` (§Т.4);
- `tests/README.md` — запись в «Историю правок»;
- `specs/VIS-13.md` (этот файл);
- `reports/coder-VIS-13.md`, `reports/tester-VIS-13.md`, `reports/reviewer-VIS-13.md`,
  `reports/cycles/VIS-13-*.json`.

**Не входит (не править):** ноутбуки, `figures/**`, `env/**`, `design/**`, `course_viz/**`,
`reports/viz-figures.json`, ADR, `tests/test_VIS08a.py`, `tests/test_AI_core_untouched.py`,
`tests/test_VIS06.py`, `tests/test_V1.py`, `tests/test_VIZ_figures.py`, `tests/test_VIS09b.py`,
`tests/test_VIS01.py`, `tests/test_VIS02b.py`, `tests/test_VIS03.py`, `tests/test_VIS04.py`,
`tests/test_VIS07.py`, `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md` (форман), `site/build_site.py`,
перевыгонка фигур.

## Факты разведки (было → стало; числа — из файлов)

Общие факты после VIS-08a (источники — `figures/l02/manifest.json`, `reports/viz-figures.json`):
- `figures/l02` статичных фигур **19 → 18** (`reports/viz-figures.json` l02 `static_figures == 18`,
  `static_svg == 18`; interact `c34`/`c40` на месте, `interact_sets == 2`).
- Корпусные totals: `static_figures 207→203`, `svg_files 1252→1244`; `interact_sets 35`,
  `lessons_with_figures 23` — без изменений (`reports/viz-figures.json` стр. 817–824).
- FWER-ячейка (подглядывание): была `c101`, стала **`c100`** и перекрашена (`#e74c3c → cv.color('h1')`).
  Новые sha (`figures/l02/manifest.json`, записи `c100`):
  light `89fc273c3e4e0f27b67c1db99811313735ade58330e75e33464f85bfbec79966`,
  dark  `74a56d5ea20219904f7c8227c92169cd8595e8be5d0e9e112805e06494c0f8dd`.
- `c77 → c76` (`c76-light.svg`/`c76-dark.svg`), `c41` удалена (снятый дубль Т.3).
- l02 markdown: base64 **нет** (0 вхождений `data:image/…;base64`); две иллюстрации теперь файлами —
  ячейка `#6` `![…](assets/l02_evidence_pyramid.png)`, ячейка `EKCHvEqVdW_c`
  `![…](assets/l02_pregnancy_test.jpeg)`; GIF-кадры Т.4 — `<img src="assets/l02_power_n.png">` /
  `assets/l02_peeking.png`.

### `tests/test_ENV58.py` (3 упавших)

| Тест | Было | Стало |
|---|---|---|
| `test_inv_178_l02_markdown_has_no_base64_images` | `ILLUSTRATIONS` = 2 base64 (`#6` png sha `d4b31fba…`, `EKCHvEqVdW_c` jpeg sha `745c03b5…`) | base64 в markdown л02 — **ноль**; иллюстрации — файлы `assets/l02_evidence_pyramid.png` / `assets/l02_pregnancy_test.jpeg` в тех же ячейках |
| `test_inv_178_detector_returned_picture_is_red` | детектор: вставка base64 в любую ячейку → «вне перечня» | тот же детектор (перечень пуст ⇒ **любой** base64 вне перечня); «нетронутая копия зелёная» теперь при 0 base64 |
| `test_inv_58_2_manifest_matches_notebook_and_files` | `OLD_CELLS` 14 (с `c41`,`c77`,`c101`), пар `17`, `C101_SHA256`, `by_cell["c101"]`, `not glob("c100-*.svg")` | `OLD_CELLS` 13 (без `c41`; `c77→c76`, `c101→c100`), пар `16`, `C100_SHA256` (см. выше), `by_cell["c100"]`, `not glob("c101-*.svg")` |

Точные правки `test_ENV58.py`: стр. 78–79 `OLD_CELLS` (−`"c41"`, `"c77"→"c76"`, `"c101"→"c100"`);
стр. 82–83 `C101_SHA256` → `C100_SHA256` = новые light/dark (значения выше, из манифеста);
стр. 213 `== 17` → `== 16`; стр. 214–216 `by_cell["c101"]` → `["c100"]`, имена `("c100-light.svg",
"c100-dark.svg")`, sha `C100_SHA256`; стр. 217 `glob("c100-*.svg")` → `glob("c101-*.svg")`.
ENV-178: `ILLUSTRATIONS` (стр. 88–93) — base64-перечень → **пуст** (в markdown л02 0 base64); вместо
него — точечная проверка ровно двух бывших иллюстраций как **файлов** `assets/` (присутствие файла +
ссылка из той же ячейки `#6`/`EKCHvEqVdW_c`), **без** sha-payload. GIF-кадры `assets/l02_power_n.png`/
`l02_peeking.png` — **вне** ENV-178 (их держит VIS-92 в `test_VIS08a.py`), в этот перечень не входят;
не переносить в л02 сканер всех растровых файлов (`RASTER_FILE_ITEM` ENV-58c) — он бы зацепил кадры.
`BASE64_ITEM`/детектор возврата base64 остаются (0 base64 — зелёно, любой возврат — красно); кейсы
детектора «подмена/удаление base64-иллюстрации» (стр. 168–178) заменяются на «удаление/переименование
файла иллюстрации».

### `tests/test_VIS09c.py` (3 упавших)

| Тест | Было | Стало |
|---|---|---|
| `test_inv_vis79_figures_rebuilt_bytes_unchanged` | `C101_LIGHT/DARK` = `e575a4ca…`/`a822d462…`; refs `{'c101': …}`; `REPORT_TOTALS` 207/35/23/1252; `l02.static_figures == 19` | `C100_LIGHT/DARK` = `89fc273c…`/`74a56d5e…`; refs `{'c100': …}`; `REPORT_TOTALS` 203/35/23/1244; `l02.static_figures == 18` |
| `test_inv_79_detector_changed_svg_or_tool_sha_caught` | `cell = 'c101' if slug=='l02'` | `cell = 'c100' if slug=='l02'` |
| `test_inv_vis82_hero_requires_svg_font_at_least_n` | `for cid in ('c15','c18','c101')` | `for cid in ('c15','c18','c100')` |

Точные правки `test_VIS09c.py`: стр. 80–81 `C101_LIGHT/DARK` → `C100_LIGHT/DARK` (новые sha);
стр. 84 `REPORT_TOTALS` 207→203, 1252→1244 (35/23 без изменений); стр. 756 refs `'c101'→'c100'`;
стр. 791 `static_figures == 19` → `== 18`; стр. 808 `'c101'→'c100'`; стр. 1093 `'c101'→'c100'`;
докстринги стр. 37/39/1066 (`c15/c18/c101` → `c15/c18/c100`) и устаревший комментарий стр. 86
(`115 520 — c41/v3-02-sample-size` → источник теперь вывод `c40`). `GEN026_*` (l16) и `TOOL_SHA` не
меняются (VIS-08a не трогает l16). VIS-80/VIS-83/VIS-99 остаются зелёными (не правятся).

### `tests/test_ENV01.py` — `ALLOWED_RX` (Т.4)
`^tests/test_ENV58\.py$` (стр. 856) и `^tests/test_VIS09c\.py$` (стр. 1033) **уже** покрыты. Новых —
четыре (пути VIS-13):

```python
    # VIS-13 (ре-бейзлайн стражей ENV-58/VIS-09c после VIS-08a): спека, тест-контроль, отчёты, циклы.
    r"^specs/VIS-13\.md$",
    r"^tests/test_VIS13\.py$",
    r"^reports/(coder|tester|reviewer)-VIS-13\.md$",
    r"^reports/cycles/VIS-13-.*\.json$",
```

## Требуемый результат

- **Т.1** `tests/test_ENV58.py`: ENV-178 переформулирован под Т.5 VIS-08a — base64 в markdown л02 **нет**
  (ужесточение); две бывшие иллюстрации проверяются как файлы `assets/l02_evidence_pyramid.png` /
  `assets/l02_pregnancy_test.jpeg` (присутствие + ссылка из ячеек `#6`/`EKCHvEqVdW_c`), GIF-кадры — вне
  ENV-178; детектор возврата base64 — красный. `OLD_CELLS` 13 ячеек (без `c41`, `c76`/`c100`), `17→16`
  пар, `C100_SHA256` = sha файлов `figures/l02/c100-{light,dark}.svg`, `not glob("c101-*.svg")`.
- **Т.2** `tests/test_VIS09c.py`: VIS-79 — `C100_*` sha = файлам, `REPORT_TOTALS` 203/1244 (35/23), refs
  и детектор `c100`, `l02.static_figures == 18`; VIS-82 — кортеж/докстринги `c100`. VIS-80/83 не тронуты.
- **Т.3** `tests/test_VIS13.py` (новый): VIS-105…107 (§Инварианты) + детекторы.
- **Т.4** `tests/test_ENV01.py`: +4 строки `ALLOWED_RX` (выше).
- **Т.5** `tests/README.md`: строка про `test_VIS13.py` и ре-бейзлайн (ENV-58 base64→ноль, c41 снят,
  c101→c100; VIS-09c totals 203/1244, `static_figures` l02 18, VIS-79/82 c100).

## Критерии приёмки

1. 6 перечисленных тестов зелёные: `test_ENV58.py::test_inv_178_l02_markdown_has_no_base64_images`,
   `::test_inv_178_detector_returned_picture_is_red`, `::test_inv_58_2_manifest_matches_notebook_and_files`,
   `test_VIS09c.py::test_inv_vis79_figures_rebuilt_bytes_unchanged`,
   `::test_inv_79_detector_changed_svg_or_tool_sha_caught`, `::test_inv_vis82_hero_requires_svg_font_at_least_n`.
2. Ре-бейзлайн не ослабил проверок: «base64 нет» — **ужесточение** (перечень сузился до ∅); sha-эталоны и
   totals — точные равенства (`==`, не `>=`) со значением, прочитанным из файла/манифеста; детекторы
   (возврат base64, подмена sha, подмена totals) по-прежнему красные.
3. `tests/test_ENV01.py::test_ENV01E_diff_within_whitelist` зелёный (4 новые строки покрывают VIS-13).
4. `tests/test_VIS13.py` не содержит `slides <число>` (ENV-181) и не исполняет `site/build_site.py`/перевыгонку.
5. Быстрый блок зелёный: `test_ENV58.py`, `test_VIS09c.py`, `test_VIS13.py`, `test_ENV01.py` (+ регресс
   `test_VIS08a.py`, `test_VIS09b.py`, `test_VIS01.py`, `test_VIS02b.py`, `test_AI_core_untouched.py`).

## Инварианты

- **VIS-105** (ENV-58 зелёный, факт): в markdown л02 `data:image/…;base64` нет (0 вхождений); файлы
  `assets/l02_evidence_pyramid.png` и `assets/l02_pregnancy_test.jpeg` существуют и упомянуты в ячейках
  `#6`/`EKCHvEqVdW_c`; `C100_SHA256` == sha256(`figures/l02/c100-{light,dark}.svg`); `OLD_CELLS` ⊆ ячейкам
  манифеста, без `c41/c77/c101`, с `c76/c100`; детектор — вставка base64 в любую markdown-ячейку л02 красная.
- **VIS-106** (VIS-09c VIS-79/82 зелёные, факт): `C100_*` sha == sha256 файлов `c100`; `REPORT_TOTALS`
  == {static_figures 203, interact_sets 35, lessons_with_figures 23, svg_files 1244}; `l02.static_figures`
  == 18; VIS-82 обращается к фигуре `c100` (не `c101`); детекторы подмены sha/totals красные; VIS-80/VIS-83
  (и VIS-99 в `test_VIS08a.py`) не ослаблены — их тесты не правятся.
- **VIS-107** (границы): дифф `START..<закрывающий VIS-13>` ⊆ «Разрешённые пути», путей из «Не входит»
  (`figures/`, `env/`, ноутбуки, `test_VIS08a.py`, `test_AI_core_untouched.py`, `test_V1.py`,
  `test_VIZ_figures.py`, `reports/viz-figures.json`, ADR, бэклог/PROGRESS) нет; детекторы списков и
  синтетической истории.

## Риски

- **Не ослабить**: «base64 нет» — это **ужесточение**, не заглушка; новое ожидание = факту на диске,
  а не подгонка под тест. `assert ==`, не `>=`; детекторы сохраняются.
- **Sha руками — дефект**: `C100_SHA256` кодер берёт из `figures/l02/manifest.json` (записи `c100`),
  а не набирает; тестер сверяет независимо (`sha256` файлов `c100-{light,dark}.svg`).
- **`c77→c76` без sha-пина**: `OLD_CELLS` только присутствие `c76`; лишнего sha-эталона не добавлять
  (минимальная правка).
- **VIS-82 `cells['c101']`** — KeyError по факту; замена строго на `c100` (это та же фигура FWER, сдвиг
  позиции после снятия `c41`), не «любой id».
- **VIS-79 «дифф не трогает файлы фигур»** (`_task_paths`) — относится к диффу VIS-09c (заморожен
  `cd77f9e`), не к VIS-13; его не менять.
- **ENV-181 / VIS-99 / VIS-80/83** — не тронуты; `test_VIS13.py` без `slides <число>`, `metadata.slideshow`
  не читается в новом тесте.

## План

1. Кодер: Т.1 `test_ENV58.py` (ENV-178→ноль base64 + файлы иллюстраций; `OLD_CELLS`/`C100_SHA256`/`16`/
   `c100`/`c101-*.svg`), Т.2 `test_VIS09c.py` (VIS-79/VIS-82), Т.4 `ALLOWED_RX` (+4), Т.5 `tests/README.md`.
2. Кодер: Т.3 `tests/test_VIS13.py` (VIS-105…107 + детекторы).
3. Тестер: 6 тестов зелёные + детекторы (возврат base64, подмена sha/totals, `c101`→`c100`); независимая
   сверка sha/totals с файлами/манифестом; регресс `test_ENV01.py`, `test_VIS08a.py`, `test_VIS09b.py`,
   `test_VIS01.py`, `test_VIS02b.py`, `test_AI_core_untouched.py`; `site/build_site.py` **не** запускается.
4. Ревьюер: PASS по критериям (не «тесты зелёные»). Один коммит `VIS-13: …`; PROGRESS/бэклог — форман.

## Что НЕ делается

- Не меняются ноутбуки, `figures/**`, `env/**`, `design/**`, `course_viz/**`, `reports/viz-figures.json`.
- Не ре-бейзлайнятся `test_VIS08a.py`, `test_AI_core_untouched.py`, `test_V1.py`, `test_VIZ_figures.py`,
  `test_VIS06.py`, `test_VIS09b.py`, `test_VIS01.py`, `test_VIS02b.py`, `test_VIS03.py`, `test_VIS04.py`,
  `test_VIS07.py` (эти стражи VIS-08a уже привёл в соответствие факту; VIS-08a/V1/VIZ_figures/VIS06 — вне VIS-13).
- Не ослабляются VIS-31/32/33/34/77/78/80/81/83/99 — VIS-09c правится только в трёх тестах VIS-79/VIS-82.
- Не перевыгоняются фигуры, не запускается `site/build_site.py`, не трогается `metadata.slideshow`.
- Не выполняется ENV-59 (перевыпуск экспорта) — отдельная задача ENV-трека.

## Уточнение формана (2026-12-19): осиротевшие файлы `figures/l02|l04`

**Найдено (кодер VIS-13, расхождение 1; подтверждено форманом):** после VIS-08a в `figures/` остались 16 tracked-файлов, которых нет в
манифестах (удалённые/сдвинутые ячейки): `figures/l02/` — `c101-*` (2), `c41-*` (2), `c77-*` (2) = 6; `figures/l04/` — `TUvTnG90daBO-*` (2),
`c35-*` (2), `c51-*` (2), `c78-*` (2), `wpgH-4J28ndK-*` (2) = 10. В остальных 22 занятиях сирот 0. `test_inv_58_2_manifest_matches_notebook_and_files`
остаётся красным («устаревшие c101-*.svg не удалены») — VIS-13 не вправе был трогать `figures/**`.
**Т.6 (добавлено):** в VIS-13 удалить эти 16 файлов (`git rm`), `figures/**` в границах — **только удаление** перечисленных 16 файлов;
VIS-105/ENV-58 — зелёный (включая проверку устаревших); `reports/viz-figures.json`, `preview.html`, манифесты — не меняются (сироты не в
манифестах); VIS-107 — список разрешённых путей дополняется шаблоном удаления `figures/l02/{c41,c77,c101}-{light,dark}.svg` и
`figures/l04/{TUvTnG90daBO,c35,c51,c78,wpgH-4J28ndK}-{light,dark}.svg` (удаления; добавления в `figures/**` по-прежнему запрещены).
**Инвариант VIS-108:** ни в одном из 24 `figures/lNN/` нет файлов, не упомянутых в `manifest.json` (детектор: подложить сироту в копию → красный);
`tests/test_VIS13.py`; `tests/test_ENV01.py` — без новых строк (`figures/` уже покрыт).
