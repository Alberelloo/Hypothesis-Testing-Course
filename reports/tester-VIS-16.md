# Тест-отчёт VIS-16

**Задача:** VIS-16 (глобальный `min_font ≥ 13,0` через `figures/runner.py` и полная перевыгонка 24; инварианты
VIS-143, VIS-147, VIS-148, VIS-149, VIS-150) · **Спека:** `specs/VIS-16.md` · **Роль:** тестер (`tester-vis16`) ·
**Ветка:** `autonomous-merged` · **HEAD кодера:** `3481da0` · **База границ/фактов:** `d9d7f07` · **Дата:** 2026-12-21.

**Окружение:** Docker `course-tests:latest` — прогон `tests/test_VIS16.py`; нативно `.venv-tests\Scripts\python.exe` —
независимые пересчёты (без pytest), Chrome-замер через helper `test_ENV26`/`test_VIS09f`, `site/build_site.py`,
`design/build_tokens.py --check`. Ничего не устанавливалось, `--basetemp` не задавался, фигуры не перевыгонялись.

## Сводка

- **VIS-143, VIS-147, VIS-148, VIS-149, VIS-150 — все PASS. Итог: ALL_PASS.** (VIS-149 — машинная часть зелёная;
  человеческая приёмка снимков — ниже, налезания/контраст эскалированы отдельной задачей, порог не понижался.)
- `tests/test_VIS16.py`: **13 функций-тестов, 13 тестовых случаев** (без параметризации; 1101 строка);
  тестер усилил детекторы и закрыл 3 дыры (см. «Изменения тестера»).
- Docker, только `tests/test_VIS16.py` (финальная версия тестера, рабочее дерево): **`13 passed in 393.54s (0:06:33)`**,
  `EXIT=0` (лог `%TEMP%\vis16-t-vis16.log`); после коммита тестера на чистом дереве — **`13 passed in 539.64s (0:08:59)`**,
  `EXIT=0` (лог `%TEMP%\vis16-t-c.log`).
- Браузерный замер героя (нативно, CDP, только 02-7/16-10/`l08[18]` + контрольные 02-6/02-20/16-16), лог
  `%TEMP%\vis16-t-browser.log`: **02-7 и 16-10 — `data-layout="hero"`, кегль в слоте 25,009/25,010 ≥ 24**;
  `l08[18]` — `text`; `BROWSER CHECK OK` (rc 0). Дополнительно нативно `tests/test_VIS09f.py tests/test_VIS09d.py -k browser`:
  `6 passed, 25 deselected in 245.36s (0:04:05)` (до решения заказчика о сужении прогонов).
- Нативно: `site/build_site.py` — rc 0, **`env: lessons 24, slides 513`**; `design/build_tokens.py --check` — rc 0,
  `design/tokens.json: OK` (шаг (d) выполнен до решения о сужении прогонов и не повторялся).
- Широкий Docker-блок 23 файлов (шаг (a)) успел завершиться **до** сообщения заказчика о сужении:
  **`346 passed, 40 skipped, 25 deselected in 1593.29s (0:26:33)`** (дерево кодера `3481da0`; скипы — headless-Chrome
  в образе и `build.py --verify` без docker). По решению заказчика широкие прогоны не повторялись; после правок тестера
  в Docker перезапускался только `tests/test_VIS16.py` (13 passed).

## Факты (независимый пересчёт, не по отчёту кодера)

Скрипт `%TEMP%\vis16-t-verify.py` (свой regex-парсер `font-size`, без импорта тестов и без чтения
`reports/viz-figures.json` для счёта SVG; лог `%TEMP%\vis16-t-verify.log`):

- **Манифесты 24:** `static_figures=203`, `static_svg=197`, `static_png_heavy=6`, `lessons_with_figures=23`;
  PNG-ячейки ровно `{l01/Gf7CoFW24qyR ×2, l09/TwqqpRb125sI, l12/gen038, p1/6138f219, p3/cell-008}` (5 тяжёлых ячеек).
- **Статичные SVG:** 394 файла (197 light+dark), `min(font-size) ≥ 13,0` — нарушений **0**; VIS-6
  (`max × 900 / viewBox ≥ 13`) проверен на 394 файлах, **min ratio = 13.0073** — нарушений 0.
- **Interact SVG:** **850** файлов (включая `__ref`), `font-size` есть во всех 850 (файлов без текста — 0),
  **min 13.0260, max 14.5600**, `< 13,0` — 0. PNG/plotly-кадры не измеряются.
- **Данные сборки (`site_build/env/data/*.json`):** `figure_min_fonts` — **197 чисел + 6 `None`** (6 `None` — те же 5
  тяжёлых ячеек, id сверены); **min = 13.0**, **max = 20.57877**, `< 13,0` — **0**; распределение:
  `[13.0, 13.1) — 157`, `[13.1, 14) — 11`, `[14, 16) — 20`, `[16, 20.579] — 9`.
- **Свежесть:** `sha256(figures/runner.py)` = `43bb0627c7ff77b835370f856d931d7e91af1ba5f12ad13bffda4a220cc158a9`
  (это **не** `tool_sha256`; `tool_sha256` — хеш списка `TOOL_FILES`); `tool_sha256` всех 24 манифестов =
  `_env_hashes(занятие)[2]` = `732dc7b66bb122fc4b1f5a2e278c6cd950148d7de8e1833ba1e22684c7791458`;
  `_manifest_ok` — True ×24; `_verify_lesson` — `[]` ×24 (без docker); `notebook_sha256`/`requirements_sha256`
  (`cc94c7c285d2541e9f73cae760871c5adfba781fbbcdd82854a23f26b188c008`)/`docker_image_id`
  (`sha256:b42878a2ac6556eb5e4995576c89e364487d7529d0b577089d215c3ac49de905`) совпадают с манифестами базы `d9d7f07`.
- **Отчёт/превью:** `reports/viz-figures.json` fingerprint `863d7cf4638076fe72fa07554499d94bba9b362ef3ab2c3163e8a39b6fb6df6b`
  == пересчёту `test_VIZ_figures.fingerprint_of(load_manifests())`; totals
  `{lessons_with_figures: 23, static_figures: 203, static_svg: 197, static_png_heavy: 6, interact_sets: 35,
  interact_frames_svg: 400, interact_ref_svg: 25, svg_files: 1244}`; violations
  `{kegel: {static: 0, interact: 0}, foreign_color: {static: 40, interact: 42}, aspect_non_d3: {static: 146, interact: 375},
  duplicate_static_interact: 9, missing_paragraph: 0}`, `kegel_violations` по всем 23 занятиям — 0;
  `figures/viz/preview.html == build_preview.render()` (22162 байта, 68 пар / 65 SVG).
  Эталоны: `C100_LIGHT=8d1c9348…6322`, `C100_DARK=bac75f2b…1ef1`, `GEN026_LIGHT=e6af8187…0db8`,
  `GEN026_DARK=b8e175fa…ff85` — совпали с файлами и `test_VIS09c`/`ENV58`/`ENV29c`.
- **Layout/hero (независимая пересборка из сырых ноутбуков):** `env.build.build_lesson_data(nb, lesson)` +
  `figures/build.py::_load_figures`/`_load_interact` по всем 24 занятиям: **503 слайда**, deck собранных данных
  совпал с пересчётом по всем ключам (`n/layout/cells/title/figures/text_chars/fragments`) — **0 расхождений**;
  чтение **513** (l02 30, l16 19), колода **503** (l02 22, l16 17);
  layouts **`{title: 202, columns: 38, text: 261, hero: 2}`**; герои ровно
  `[('l02', 7, 'c18', aspect 3.7744, min_font 13.026, tc 38), ('l16', 10, 'gen048', aspect 3.7892, min_font 13.026, tc 37)]`,
  слот 1728 → кегль в слоте **25.009 / 25.010 ≥ 24**; `text`: `l02[6] c15` (aspect 2.9834, слот 1532.75 → 22.184),
  `l02[20] c100` (2.2863, 1174.61 → 17.001), `l16[16] b10d-funnel` (2.5351, 1302.43 → 18.851),
  `l08[18] IVjyDivJnJeg` (1.7769, 912.8 → 13.213; по старому слоту 1728 было бы 25.01); `l02[14/17/18]` (2 изображения) — `text`.
- **Сдвиги aspect (tight-bbox, база `d9d7f07` → факт):** `c18` 3.8173→3.7744, `gen048` 3.9021→3.7892,
  `c15` 2.9871→2.9834, `c100` 2.3067→2.2863, `l08[18]` 1.7780→1.7769, `b10d-funnel` 2.5694→2.5351
  (база — `env.build._figure_aspect` по SVG из `git show d9d7f07:…`). Набор героев и итоги layout не изменились.
- **Границы (независимо, git):** дифф `d98dc3b..3481da0` — **1167 путей, вне разрешённых — 0**;
  `d9d7f07..3481da0`: 1144 пути `figures/(l\d\d|p\d)/**` + 25 прочих (spec, ADR 0047/0034, `figures/runner.py`,
  `figures/viz/preview.html`, `reports/viz-figures.json`, `reports/coder-VIS-16.md`, `tests/README.md`, фикстуры,
  13 страж-тестов, `tests/test_ENV01.py`, `tests/test_VIS16.py`, `IMPROVEMENT-BACKLOG.md` — из коммита спеки);
  замороженные `env/`, `design/`, `course_viz/`, `site/` — 79 файлов байт-равны `d9d7f07`; 23 «точных» файла
  (`figures/build.py`, `palette.py`, `restyle*.py`, `fix_dark_svg.py`, `rc/matplotlibrc`, `style/dark.mplstyle`,
  `heavy.json`, `interact.json`, `timeouts.json`, `tests/exec_helpers.py`, `build_preview.py`,
  `test_AI_core_untouched.py`, `test_VIS135.py`, `test_VIS136.py`, `test_VIS13.py`, `test_VIS06.py`,
  `test_VIZ_figures.py`, `test_VIS14.py`, `test_ENV13/31/46.py`, `test_VIS02b.py`) — байт-равны; `numbers.md` — равны;
  ноутбуки 24 — байт-равны (`source` ячеек 02/16 тоже); `TOOL_FILES`: изменён **только** `figures/runner.py`;
  набор файлов `figures/(l\d\d|p\d)/` = 1653 = базе (нет пропавших/лишних), изменено 1120 не-манифестных файлов и 24 манифеста.
- **Allowlist (VIS-150):** diff `tests/test_ENV01.py` к `d98dc3b` — +3/-0, к `d9d7f07` — +4/-0, от `7edd436` — 17/0,
  от `8ebcf37` — 23/0, от `aa858c0` — 9/0 (VIS-15 5 + VIS-16 4); блок VIS-16 — ровно 4 строки без комментариев,
  прежние шаблоны не тронуты/не переставлены; `test_VIS135.py`/`test_VIS136.py` байт-равны базе; ADR 0047 ревизия 11,
  ADR 0034 ревизия 6; 13 страж-файлов изменены только в разрешённых T.6 узлах (AST + строки вне узлов равны базе).
- **Детекторы (нативно, независимо):** SVG с `font-size: 12.99px` → нарушение, `13.0`/`13.026` — чисто;
  порог `_MIN_FONT_PX21 = 12.0`, снятие min-условия и множитель без min-ветки в копии `runner.py` → красные;
  подмена `tool_sha256`/`notebook_sha256`/`requirements_sha256`/`cache_key` в копии манифеста → красная, STALE
  `_manifest_ok` → False; мутация байтов ноутбука и `env/build.py` → красная; посторонний ключ манифеста
  (`t_first`) → красная (`_vis146_manifest_problems`); мутанты layout (`min_font` героя 12.0 / aspect 1.1 → `text`,
  подмена `l02[6]`/`l08[18]` на `hero` и снятие `hero` у `l02[7]` → красные); `min_font` героя `None` героя не
  снимает. Детекторы allowlist/ревизий/стражей — внутри `test_VIS16.py` (зелёные в Docker-прогоне).

## По инвариантам

- **VIS-143 — PASS.** Манифесты/сборка/отчёт/превью и механизм подтверждены независимым пересчётом (выше).
  `test_VIS16.py`: `test_inv_vis143_manifest_counts_and_svg_min_fonts`, `…_manifests_fresh_and_verify_clean`,
  `…_built_data_min_fonts`, `…_mechanism_and_detectors`, `…_report_and_preview_consistent`.
- **VIS-147 — PASS.** layouts/герои/слоты и неизменность `text_chars`/ячеек подтверждены независимой пересборкой
  колоды из сырых ноутбуков (0 расхождений) и браузерным замером; `test_inv_vis147_layouts_heroes_and_fact`,
  `test_inv_vis147_detectors_hero_mutants`.
- **VIS-148 — PASS.** Дифф/заморозки/стражи/ядро — по git-сверке и AST; `test_inv_vis148_boundaries_and_frozen_areas`,
  `test_inv_vis148_detectors_paths_and_guards`.
- **VIS-149 — PASS (машинно и по процессу; человеческая приёмка — с оговорками, эскалация ниже).**
  Плотные фигуры (`l06-design-plane`, `l10-recursion-steps-1/2/3`, `l16 b10d-estimate`, 5 Fisher, `l17 cell-035/046`)
  min ≥ 13,0 в обеих темах; имена не потеряны/не переименованы (файлы = базе); `figure_aspects` есть; превью содержит
  обе темы `l06-design-plane`; снимки обеих тем 12 ячеек в `site_out/vis16-shots/` (24 PNG) просмотрены тестером;
  раздел «Визуальная проверка плотных фигур» в `reports/coder-VIS-16.md` есть. Оговорки — «Налезания/читаемость».
- **VIS-150 — PASS.** Allowlist-счётчики/блок, пины ревизий ADR (VIS-22 rev 11, VIS-25 rev 11, VIS-73, VIS-84 rev 6 +
  `hero в корпусе 2`, VIS-85/86/87 rev 11), `test_VIS135/136` без изменений, `tests/README.md` обновлён;
  `test_inv_vis150_env01_allowlist_exact`, `…_detectors_allowlist_blocks`, `…_adr_pins_and_detectors`.

## Налезания и читаемость (скриншоты, `site_out/vis16-shots/`; обе темы)

| Фигура | Вердикт тестера (light/dark) |
|---|---|
| `l06-design-plane` | **налезание**: подписи делений оси n (`100000…600000`) сливаются в нечитаемую строку; заголовок вплотную к графику; остальное читаемо |
| `l10-recursion-steps-1` | **налезание**: легенда поверх кривых/заголовка, аннотация разрывается легендой и выходит за поле |
| `l10-recursion-steps-2` | **налезание**: заголовки панелей «Efficacy … (под H₀)» и «Futility … (под H₁)» сталкиваются; аннотации обрезаны у правого края; подписи осей перекрываются |
| `l10-recursion-steps-3` | **налезание**: «Шаг 3a» налезает на заголовок строки, легенда поверх данных/аннотаций, нижний заголовок задевает деление оси |
| `l16 b10d-estimate` | **налезание**: легенда закрывает верхние строки T07/T30/T01/T28/T04 (части интервалов) |
| `l16-fisher-pairs`, `l16-fisher-cloud` | читаемо (заголовок вплотную к отметке 1.0, данные не закрыты) |
| `l16-fisher-region`, `l16-fisher-region-0051`, `l16-fisher-swap` | читаемо |
| `l17 cell-035`, `l17 cell-046` | light — читаемо; **dark — низкий контраст**: текст `#e8eaed` на светлых заливках ячеек (`#fff5f0`, `#e6eff4`, `#f2f5f6`, `#f0f4f6`, `#fae7dc`, `#ffffff`) — контраст ≈ **1,0–1,2:1** (на тёмных заливках 10–11:1); геометрия/кегль в порядке |

Порог 13,0 не понижался, ноутбуки/`figsize` не менялись — **эскалация отдельной задачей** (предложение формену:
**VIS-17** — перерисовка/раскладка: `l06-design-plane`, `l10-recursion-steps-1/2/3`, `l16 b10d-estimate`;
целесообразно включить `l17 cell-035/046` (контраст аннотаций в тёмной теме) и запас заголовка Fisher-пар/облака;
инварианты-предложение (номера согласовать): VIS-151 — нет наложений легенд/заголовков/аннотаций/делений в обеих темах
(человеческая приёмка по снимкам + машинные проверки геометрии, где возможно); VIS-152 — контраст текста аннотаций
≥ 4,5:1 в обеих темах (ADR 0047 D4); VIS-153 — `min(font-size) ≥ 13,0` и VIS-6 сохраняются, id фигур/ячеек не меняются,
факты layout/hero/отчёта/превью ре-бейзлайнятся по факту; VIS-154 — снимки обеих тем и вердикт в отчёте кодера).

## Оценка ре-бейзлайнов (не ослаблены?)

- `tests/fixtures/viz-figures-baseline.json`: `aspect_non_d3` static 151→146, interact 339→375, `after: VIS-16`.
  Механизм храповика сохранён («отчёт ≤ базы», `test_VIZ_figures.ratchet_problems`; проверки схемы/ключей/`after` в
  `test_VIS07` VIS-67, `test_VIS08a` VIS-96, `test_VIS16`). **Это не ослабление проверки**, но baseline по interact
  поднят на 57 следом за фактическим ростом метрики из-за tight-bbox (высота фигур выросла сильнее ширины, aspect ушёл
  от целей D3): раньше запас был 339−318=21, теперь отчёт == базе (375); будущие сдвиги aspect потребуют решения по
  базе. Законное изменение корпуса по T.3/T.6/§10 спеки; kegel 0/0, foreign_color 40/42, duplicate 9, missing 0 — без роста.
- Пилотная база: `l06 aspect_non_d3 5→6`, `l09 aspect_non_d3_interact 6→11`, `after: VIS-16`; остальные 9 ключей
  без изменений; `test_VIS07.VIOLATION_LIMITS` — по факту отчёта; `test_VIS06` VIS-18/`test_VIS07` VIS-67 сверяют
  пилотную базу с отчётом.
- `test_VIS07` VIS-67 и `test_VIS08a` VIS-96: байт-равенство фикстур `PRE` заменено на схему + храповик +
  `pilot == report` (по T.6) — не слабее по смыслу (запрет роста нарушений сохранён); `after` ограничен
  `VIS-02b`/`VIS-16` и `VIS-07`/`VIS-16`.
- `test_VIS09f` `_vis146_manifest_problems`: обязательны 3 мета-ключа (`cache_key`/`notebook_sha256`/`tool_sha256`),
  дополнительно допустимы `figures`/`interact` (факт перевыгонки), любые прочие ключи — красный; это надмножество
  ожидания спеки (3 ключа), оправдано фактом и зафиксировано кодером.
- Пины ревизий/allowlist/счётчики (`17/23/9`) и `test_VIS135/136` — по факту; инварианты не ослаблены.

## Изменения тестера

| Файл | Изменение |
|---|---|
| `tests/test_VIS16.py` | 13 функций-тестов, 1101 строка. Закрыты дыры: (1) `figure_min_fonts=None` — теперь сверяются точные id 5 тяжёлых ячеек (`HEAVY_CELL_IDS`), а не только счётчики по занятиям; (2) `test_inv_vis143_manifests_fresh_and_verify_clean` — `requirements_sha256`/`docker_image_id`/`notebook_sha256` сверяются с манифестами базы `d9d7f07`, добавлен helper `_manifest_fresh_problems` и детекторы подмены 4 полей + STALE; (3) в механизме — детекторы «снято min-условие» и «множитель без min-ветки»; (4) в VIS-147 пустая проверка `list(s['cells']) == list(s['cells'])` заменена пересборкой ячеек слайдов 02/16 из сырых ноутбуков (`build_lesson_data`), добавлен детектор снятия hero у `l02[7]`; (5) в VIS-148 байтовое сравнение с базой вынесено в `_equal_base_bytes`, добавлены детекторы мутации ноутбука и `env/build.py` и проверка, что `runner.py` отличается от базы. Все детекторы зелёные/красные в Docker-прогоне. |
| `tests/README.md` | перевод CRLF→LF (кодер закоммитил файл с CRLF: дифф к базе был 484+/482−, стал 11+/9−); добавлены примечания VIS-16 к описаниям VIS-01/07/08a/09a/09c/11/09e/09f/15 и уточнения в строку истории VIS-16 (13 тестов, тестерские детекторы). |
| `tests/test_VIS09f.py` | +3 строки: восстановлен снятый кодером детектор постороннего ключа манифеста (`t_first`) в `test_inv_vis146_rebuild_only_manifests` (проверено нативно: `_vis146_manifest_problems` ловит лишний ключ; в Docker этот файл после правки не перезапускался — по решению заказчика гонялся только `test_VIS16.py`). |
| `reports/tester-VIS-16.md` | этот отчёт. |

`test_ENV01.py`, остальные стражи, реализация, фигуры, ноутбуки, `specs/**`, ADR, бэклог, PROGRESS — не правились.

## Расхождения с кодером / спекой / заданием

1. **Формулировка «`tool_sha256` == `sha256(figures/runner.py)`»** в задании неточна: `tool_sha256` — это хеш списка
   `TOOL_FILES` (`_env_hashes`, `732dc7b6…1458`), а `sha256(figures/runner.py)` = `43bb0627…`. В коде и отчёте кодера
   всё корректно (`tool_sha256 == _env_hashes`).
2. **`l17 cell-035/046` в тёмной теме**: вердикт кодера «читаемо» для обеих тем не подтверждается — аннотации на
   светлых ячейках имеют контраст ≈1,0–1,2:1 (текст — светлая роль темы `#e8eaed`, заливки — светлая colormap).
   Дефект не вызван VIS-16 (цвет текста — роль тёмной темы), но выявлен проверкой обеих тем; вынесен в эскалацию.
3. **Браузерный факт про `text`-слайды с одной фигурой:** в `text`-раскладке одиночная фигура рендерится на всю
   ширину холста (1728): `l02[6] c15` и `l16[16] b10d-funnel` визуально дают 25,01 px (≥ 24), хотя layout = `text`
   (правило hero использует перспективный слот `min(1728, 0,65·790,4·aspect)` → 22,18/18,85 < 24);
   `l02[20] c100` рендерится в колонке 559,2 px (8,09), `l08[18]` — 434,6 px (6,29). Это поведение правила VIS-09f,
   не дефект VIS-16; зафиксировано, чтобы «text» не читался как «мелкий кегль на экране».
4. **`tests/README.md`**: кодер добавил только 2 строки и закоммитил файл в CRLF; тестер вернул LF и актуализировал
   описания (спека T.6 п.16).
5. **`_vis146_manifest_problems`**: кодер принимает надмножество ключей (`figures`/`interact` сверх трёх мета-ключей);
   спека ждала ровно 3 ключа — принято как факт (см. выше), тестер вернул снятый детектор `t_first`.
6. Существенных нарушений инвариантов VIS-143/147/148/149/150 не найдено.

## Границы

`git status` после коммита тестера: чистое дерево, кроме untracked `research/` и `docs/design/voice-defense*`
(файлы заказчика, не трогались). Изменённые тестером пути: `tests/test_VIS16.py`, `tests/README.md`,
`tests/test_VIS09f.py`, `reports/tester-VIS-16.md` — все ⊆ разрешённых спекой/заданием. Коммит не пушился.

## Прогоны (дословные последние строки)

1. **Docker, только `tests/test_VIS16.py` (финальная версия тестера; шаг 1 решения заказчика):**
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS16.py -q -m "not slow" -p no:cacheprovider -rfEs
.............                                                            [100%]
13 passed in 393.54s (0:06:33)
EXIT=0
```
   После коммита тестера, чистое дерево (та же команда):
```
.............                                                            [100%]
13 passed in 539.64s (0:08:59)
EXIT=0
```
2. **Chrome-замер героя (нативно, CDP, свой скрипт; шаг 2):**
```
l02[7] c18: layout=hero k=0.6667 img_w=1727.9680080863084 min_font=13.026 font_in_slot=25.009 N=24 => HERO
l16[10] gen048: layout=hero k=0.6667 img_w=1727.9835720433703 min_font=13.026 font_in_slot=25.010 N=24 => HERO
l08[18] IVjyDivJnJeg: layout=text k=0.6667 img_w=434.6403924210147 min_font=13.026 font_in_slot=6.291 N=24 => TEXT
l02[6] c15: layout=text k=0.6667 img_w=1727.9835720433703 min_font=13.026 font_in_slot=25.010 N=24 => HERO
l02[20] c100: layout=text k=0.6667 img_w=559.2340801241709 min_font=13.026 font_in_slot=8.094 N=24 => TEXT
l16[16] b10d-funnel: layout=text k=0.6667 img_w=1727.999136000432 min_font=13.026 font_in_slot=25.010 N=24 => HERO
BROWSER CHECK OK
```
(`rc=0`; `=> HERO/TEXT` в строке — это сравнение `font_in_slot` с N для справки; layout берётся из `data-layout`.)
3. **Docker, широкий блок 23 файлов (шаг (a), завершён до сужения); дерево кодера `3481da0`:**
```
346 passed, 40 skipped, 25 deselected in 1593.29s (0:26:33)
```
4. **Chrome pytest (нативно, до сужения):** `tests/test_VIS09f.py tests/test_VIS09d.py -k browser` →
```
6 passed, 25 deselected in 245.36s (0:04:05)
```
5. **Нативно (шаг (d), до сужения):** `site/build_site.py` → `env: lessons 24, slides 513` (rc 0);
`design/build_tokens.py --check` → `design/tokens.json: OK` (rc 0).

## Итог

**ALL_PASS.** VIS-143 — PASS (394 static SVG + 850 interact SVG `min ≥ 13,0`, 197 чисел + 6 `None` с точными id,
VIS-6 сохранён, `tool_sha256` = `_env_hashes` = `732dc7b6…1458`, `_manifest_ok`/`_verify_lesson` чисты, отчёт/превью
согласованы, детекторы красные); VIS-147 — PASS (513/503/22/17, layouts 202/38/261/2, герои `l02[7] c18` и
`l16[10] gen048` 25,01 ≥ 24, прочие `text`, независимая пересборка колоды и Chrome-замер согласны, детекторы красные);
VIS-148 — PASS (дифф 1167 путей ⊆ разрешённых, заморозки/ноутбуки/TOOL_FILES/стражи — по факту, ядро не ослаблено);
VIS-149 — PASS (плотные ≥ 13,0, файлы = базе, снимки обеих тем просмотрены; налезания `l06-design-plane`,
`l10-recursion-steps-1/2/3`, `l16 b10d-estimate` и низкий контраст `l17 cell-035/046` в тёмной теме —
эскалация отдельной задачей VIS-17, порог не понижен, ноутбуки не тронуты); VIS-150 — PASS (allowlist +4 (к базе),
17/23/9, пины ревизий 11/6, `test_VIS135/136` без изменений, README обновлён). Провалов нет.
