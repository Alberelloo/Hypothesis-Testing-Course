> **Отменено ADR 0061** (P1-06: презентационный слой удалён).

# VIS-23 · l10-recursion-steps шаг 2: aspect 2,70 → 3,0 (D3) — долг после VIS-17

**Статус:** в работе (полный цикл в одном лице: спека → фигура → перевыгонка → тесты → отчёт → коммит).
**Трудоёмкость:** S. **Ветка:** main. **База:** `b682209` (HEAD на старте VIS-23).
**Источник:** `IMPROVEMENT-BACKLOG.md`, `### VIS-23`; контекст — `specs/VIS-17.md` §2.3, §T.5; `docs/decisions/0047-visual-language.md` D3 (ревизия 14).

## 1. Зачем

После VIS-17 фигура `l10-recursion-steps-2` (шаг 2 свёртки, ячейка `l10-recursion-steps`, idx 33,
лекция 10) имеет aspect **2,7005** (light-SVG 896,516 × 331,977 pt) — вне типоразмера D3 «широкий 1×3»
(aspect 3,0 ± 0,1). Это единственный оставшийся долг по аспекту после VIS-17; `aspect_non_d3.static`
в актуальном отчёте равен **141** (после VIS-22/25/26/30 он снизился со 145; факт подтверждён
`reports/viz-figures.json` и `tests/fixtures/viz-figures-baseline.json` `after: "VIS-26"`).
Цель — вернуть фигуру в D3: aspect ∈ [2,9; 3,1], не потеряв кегль (min_font ≥ 13,0, VIS-6),
читаемость и отсутствие налезаний. `aspect_non_d3.static` по факту 141 → **140**.

## 2. Решение

### 2.1. Что правим

- **Только source** ячейки `l10-recursion-steps` в `1. Дизайн и анализ экспериментов/10. Futility-анализ/lecture.ipynb`:
  `fig = plt.subplots(1, 2, figsize=(12.0, 4.5))` → **`figsize=(13.9, 4.5)`** (один литерал; шире, высота та же).
  Остальной код, тексты, числа, `ymax = pe.max() * 2.0`, позиции аннотаций, `tight_layout(rect=(0, 0, 1, 0.90))`,
  `suptitle`, `plt.show()` ×3 — без изменений. `outputs`/`execution_count` ячейки не трогаем (VIS-17/27:
  `execution_count is None`, outputs — из `figures/l10/run-outputs.json`).
- Перевыгонка **только l10** (`python figures/build.py --lesson 10`, Docker `course-tests:latest`):
  меняются `figures/l10/l10-recursion-steps-2-{light,dark}.svg`, манифест `figures/l10/manifest.json`
  (sha этих файлов, `notebook_sha256`, `cache_key`, тайминги `interact`), остальные SVG/интеракт-файлы l10
  и `l10-recursion-steps-1/3` — byte-equal базе.
- Штатно пересобрать `reports/viz-figures.json` (`tests/test_VIZ_figures.py -m slow -k report_rebuild`),
  `figures/viz/preview.html` (`figures/viz/build_preview.py`), базы
  `tests/fixtures/viz-figures-(pilot-)?baseline.json` (`after` → `"VIS-23"`, violations — факт отчёта).
- `docs/decisions/0047-visual-language.md` — только **факт** в аддендуме D3 (ревизия 14): фактический
  aspect `l10-recursion-steps-2` после VIS-23 и `aspect_non_d3.static` 141 → 140; **номер ревизии не меняется**
  (нового решения нет, D3 не пересматривается; история ревизий не дополняется — конвенция VIS-18/VIS-22/VIS-26
  пинит текущую ревизию 23 и последнюю строку истории «VIS-30»).
- `tests/test_VIS17.py` — факты: `aspect_non_d3.static == 141 → 140` (VIS-151/153), `baseline['after'] == 'VIS-26'`
  → `'VIS-23'`, диапазон aspect `l10-recursion-steps-2` ∈ [2,9; 3,1] (VIS-151), источник l10-ячейки принимает
  sha VIS-23 (VIS-154: строгое исключение по sha, не ослабление). Остальные проверки не ослабляются.
- Прочие тесты-стражи, пинящие факт отчёта/реестра: `aspect_non_d3` static 141 → 140 (test_VIS22/25/26/26_*),
  реестр 494 → 498 (test_VIS18/22/25/26*/27/29/30), порядок хвоста реестра (VIS-23 перед VIS-18),
  допустимое множество `after` в test_VIS07/test_VIS08a (+ `'VIS-23'`).
- `tests/allowlist_registry.py`: блок `('VIS-23', (…4 rx…))` перед `VIS-18`;
  `FROZEN` — добавить `'VIS-23'` в список исключений (FROZEN остаётся 439 строк, содержимое не меняется);
  `tests/test_ENV01.py::ALLOWED_RX` — те же 4 строки перед блоком VIS-18 (литерал = flatten(BLOCKS), 498).
- `tests/test_VIS23.py` — новый: инварианты VIS-183, VIS-184.
- `tests/README.md` — строка `tests/test_VIS23.py`.
- `reports/coder-VIS-23.md`, `reports/tester-VIS-23.md`, `reports/reviewer-VIS-23.md`,
  `reports/cycles/VIS-23-*.json`.
- `docs/PROGRESS.md`, `IMPROVEMENT-BACKLOG.md` — **не правит** кодер (закрытие — форман; в boundary-тесте
  VIS-23 они в `ACCOUNTING_PATHS`).

### 2.2. Границы (запрещено)

- Ядро 03/07/12/15 и П1–П2; любые другие занятия/ноутбуки; `figures/runner.py`, `figures/restyle*.py`,
  `figures/palette.py`, `figures/build.py`, `figures/viz/build_preview.py`, `TOOL_FILES`, `course_viz/**`,
  `env/**`, `design/**`, `site/**`, `tests/viz-figures-config.json` — byte-equal базе.
- Фигуры/манифесты других занятий (`figures/l*/**` кроме `figures/l10/**`), `figures/l10/interact/**` — byte-equal.
- `reports/viz-figures.json` и `figures/viz/preview.html` руками не править — только генераторы.
- Числа в отчётах — только из вывода кода/сборки.
- Не ослаблять VIS-1…VIS-182: число test-функций стражей не уменьшается, детекторы остаются.

## 3. Инварианты

**VIS-183 (фигура).** `figures/l10/l10-recursion-steps-2-{light,dark}.svg`:
(a) aspect (viewBox w/h) ∈ [2,9; 3,1] в обеих темах (факт — из SVG), при этом `l10-recursion-steps-1/3` не
изменились (aspect/`viewBox` равны базе); (b) `min(font-size)` ≥ 13,0 и VIS-6 (`max × 900 / viewBox_width` ≥ 13)
в light и dark; (c) bbox-проверка: тексты внутри viewBox, однострочные тексты одной базовой линии не
пересекаются, заголовки/аннотации не пересекают кривые/друг друга (тем же геометрическим детектором
`test_VIS17.geometry_problems`, что и VIS-151, с записью факта); (d) `figure_min_fonts` ≥ 13,0 и
`figure_aspects` в данных сборки — 3 аспекта ячейки, второй ∈ [2,9; 3,1]; (e) layout/hero l10 не изменились:
layouts корпуса и список героев — как в VIS-30 (факт сборки; `l10[13]` — `columns`, как прежде).
Детекторы: сужение viewBox мутанта → красный; подмена aspect в данных → красный.

**VIS-184 (перевыгонка, эталоны, храповик, границы).** (a) l10-манифест свежий (`_manifest_ok`,
`_verify_lesson == []`, `notebook_sha256` = sha текущего ноутбука, `tool_sha256`/`requirements_sha256`/
`docker_image_id` — прежние); изменились sha ровно `l10-recursion-steps-2` light+dark; остальные SVG l10
(в т.ч. шаги 1/3) и `interact/**` byte-equal базе; sha файлов == манифесту == `_facts.figure_sha`.
(b) `reports/viz-figures.json`: fingerprint == пересчёту `_facts.report_fingerprint()`, totals как в VIS-30
(212/206/6/35/400/25/1262/23), violations: `aspect_non_d3.static == 140`, `interact == 375`,
`foreign_color` 40/42, `kegel` 0/0, `missing_paragraph` 0, `duplicate_static_interact` 9;
`figures/viz/preview.html` == `build_preview.render()`. (c) базы: `viz-figures-baseline.json` `after == 'VIS-23'`
и violations == отчёту; храповик `ratchet_problems(отчёт, база) == []`; пилотная база не изменилась.
(d) Реестр: `len(flatten(BLOCKS)) == len(ALLOWED_RX) == 498`, блок `VIS-23` (4 rx) перед `VIS-18`
(`[-1]=VIS-18`, `[-2]=VIS-23`, `[-3]=VIS-29`, `[-4]=VIS-30`), `FROZEN` = 439 строк базы; `test_ENV01E` зелёный.
(e) Границы: дифф VIS-23 (коммиты `VIS-23:` + рабочее дерево) ⊆ разрешённых путей; в ноутбуке 10 изменена
только source-ячейка `l10-recursion-steps` (sha VIS-23), прочие ячейки/ноутбуки byte-equal; замороженные
области/инструменты byte-equal. (f) VIS-1…182 не ослаблены: множества test-функций стражей ⊇ базы `b682209`,
изменения тестов — только факты (141→140, 494→498, after/+VIS-23, sha VIS-23), детекторы живы; сборка сайта
и `test_ENV01E` зелёные. (g) `test_VIS17.py`, `test_VIS30.py`, `test_VIS29.py`, `test_VIS18.py`,
`test_ENV01.py -k ENV01E`, `test_VIS07.py -k "not verify"`, `test_VIS08a.py` (кроме docker-npipe) — по факту.

## 4. План

1. Спека (этот файл) + блок реестра VIS-23.
2. Правка source ячейки; перевыгонка l10 (системный Python 3.13, Docker, короткий TEMP).
3. Штатная пересборка отчёта, превью, баз.
4. Обновление пинов test_VIS17/22/25/26*/27/29/30/07/08a/18, новый `tests/test_VIS23.py`.
5. ADR 0047 (факт), tests/README, отчёты ролей, цикл; коммиты `VIS-23: …`; `git push origin main`.
6. Прогоны: `test_VIS23`, `test_VIS17 -q -m "not slow and not aggregator"`, `test_VIS30 -q`, `test_VIS29 -q`,
   `test_VIS18 -q -m "not slow and not aggregator"`, `test_ENV01 -q -k ENV01E`, `test_VIS22 -q -m "not slow
   and not aggregator"`, `test_VIS07/VIS16 -k "not verify"`, сборка сайта.
