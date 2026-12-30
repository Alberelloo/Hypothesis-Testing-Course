> **Отменено ADR 0061** (P1-06: презентационный слой удалён).

# VIS-24 · χ² на 02-19 (ячейка `JNAjYPDtFpqr`): читаемость после выноса легенд

**Статус:** в работе (полный цикл в одном лице: спека → фигура → перевыгонка → тесты → отчёт → коммит).
**Трудоёмкость:** S. **Ветка:** main. **База:** `e0466f4e` (HEAD на старте VIS-24).
**Источник:** `IMPROVEMENT-BACKLOG.md`, `### VIS-24`; контекст — `specs/VIS-22.md` (VIS-181: легенды наружу),
`specs/VIS-25.md` (колода 02: слайд 19 = χ², 28 слайдов), `docs/decisions/0047-visual-language.md` D3 (ревизия 23).

## 1. Зачем

После VIS-22 (легенды вынесены под оси) χ²-фигура `JNAjYPDtFpqr` (слайд 02-19, `text`-раскладка: 1 фигура +
текст 432 знака; в бэклоге «02-16» — номер до VIS-25) стала мелкой: viewBox 1323,46×759,01 pt, aspect 1,7437,
на слайде фигура 818×469 px холста 1920×1080; `min(font-size)` 13,026 (SVG-единицы) → 8,05 canvas px →
**5,42 CSS px** при 1280×900. Причина: `plot_chi2_results` задавал `figsize=(20, 6)`, легенды с большими
отрицательными `bbox_to_anchor` (−0,82 / −0,66 / −0,42) растягивали tight-bbox по вертикали до 759 pt, а
`plot_pvalue_cdf`/`suptitle` — явные `fontsize=10/14`, которые `_enforce_min_font21` дотягивал до порога 13.
Данные не перекрыты, обрезаний нет — дефект только читаемости.

## 2. Решение

### 2.1. Что правим

**Выбран вариант «крупнее фигура в той же раскладке» (не 2 слайда):** одна идея — χ²-тест (наблюдаемые/ожидаемые
частоты, доли, накопленные доли p-value) — остаётся на одном слайде 02-19. Разбиение на 2 слайда меняло бы
разметку/текст колоды (28 → 29 слайдов, TOC, deck-digest, все пины VIS-25/26/30) ради того же результата;
компактная перекомпоновка существующей фигуры даёт целевой кегль без правки текстов и раскладки.

- **Только source** ячейки `JNAjYPDtFpqr` в `1. Дизайн и анализ экспериментов/02. Введение в тестирование
  гипотез и дизайн AB/lecture.ipynb` (функция `plot_chi2_results`):
  - `figsize=(20, 6)` → **`figsize=(21.5, 6)`** (правило D3: базовый кегль фигуры = 13·width_pt/900 растёт
    с шириной; aspect → 3,0 — D3);
  - `ax_counts.legend(...)` / `ax_relative.legend(...)` удалены из середины; `plot_pvalue_cdf(...)` остаётся
    без изменений (её легенда снимается через `ax_pvalues.get_legend().remove()`, титул оси —
    `ax_pvalues.title.set_fontsize(plt.rcParams['axes.titlesize'])`; общий helper `plot_pvalue_cdf` и его
    другие вызовы не тронуты);
  - `plt.suptitle(subtitle, y=1.02)` без `fontsize=14` (кегль по D3 — `figure.titlesize`);
  - `plt.tight_layout()`; затем одна петля: для `ax in (ax_counts, ax_relative, ax_pvalues)` —
    `ax.legend(loc='upper center', bbox_to_anchor=(0.5, -0.52), ncol=2, frameon=False, borderaxespad=0.0,
    fontsize=0.9 * plt.rcParams['legend.fontsize'])`. Легенды создаются **после** `tight_layout` — оси не
    сжимаются, легенды встают под подписями осей и не перекрывают их; подписи и число легенд — прежние.
  - `outputs`/`execution_count`/`metadata` ячейки не трогаем; outputs остальных ячеек/ноутбука не трогаем.
- **Перевыгонка только l02** (`py -3.13 figures/build.py --lesson 02`, Docker `course-tests`,
  `TEMP=C:\v24t`): меняются `figures/l02/JNAjYPDtFpqr-{light,dark}.svg` и `figures/l02/manifest.json`
  (`notebook_sha256`, `cache_key`, sha этих двух SVG); прочие 23 фигуры и interact — byte-equal базе.
- Штатно: `reports/viz-figures.json` (`pytest tests/test_VIZ_figures.py -m slow -k report_rebuild`),
  `figures/viz/preview.html` (`python figures/viz/build_preview.py`), `tests/fixtures/viz-figures-baseline.json`
  (`after: "VIS-24"`, violations = факт отчёта).
- `docs/decisions/0047-visual-language.md` — только **факт** в аддендуме D3 (ревизия не меняется: 23; нового
  решения нет). `tests/README.md` — секция VIS-24.
- Реестр `tests/allowlist_registry.py`: блок `('VIS-24', 4 rx)` перед `VIS-18`; `'VIS-24'` в исключение FROZEN
  (FROZEN остаётся 439 строк); `tests/test_ENV01.py::ALLOWED_RX` — те же 4 строки перед VIS-18; **498 → 502**.
- Пины: `test_VIS18` (502, хвост `[-1]=VIS-18, [-2]=VIS-24 (4), [-3]=VIS-23 (4), [-4]=VIS-29 (3),
  [-5]=VIS-30 (13), [-11]=VIS-17`; FROZEN-исключение), `test_ENV01`, `test_VIS23` (502, хвост, baseline
  `after 'VIS-24'`, report/preview/fp), `test_VIS22` (502, допуск source χ²-ячейки по записи VIS-24),
  `test_VIS25/26/26_01/26_03/26_04/26_05/26_06/26_16` (502, report sha/fp, preview sha; `test_VIS26_01` — манифест
  l02: ровно JNAj), `test_VIS27` (502, report/fp/baseline sha, source l02[110] = sha VIS-24, изменённые figures
  l02 = JNAj + manifest l02, манифест l02: только JNAj), `test_VIS29` (502, хвост, дифф VIS-24 вынесен в свой
  boundary-тест), `test_VIS30` (502, хвост, report/preview/fp, deck-digest 02 = новый + проверка возврата к
  dd16765 при базовом source, манифест l02 в VIS-208/VIS-206: только JNAj), `test_VIS07/08a` (`after` + VIS-24),
  `test_VIS17` (`after == 'VIS-24'`), `test_VIS09f` (sha ноутбука 02),
  `tests/test_AI_core_untouched.py` — слой `PINNED_EDITS_VIS24` (одна ячейка 02: `("02","JNAjYPDtFpqr")`,
  source sha VIS-24), допуск в guards VIS-22/VIS-08a, детектор мутанта source VIS-24.
- `tests/test_VIS24.py` — новый (VIS-185, VIS-186).
- `reports/coder-VIS-24.md`, `reports/tester-VIS-24.md`, `reports/reviewer-VIS-24.md`;
  `reports/cycles/VIS-24-round-1.json`.
- `docs/PROGRESS.md`, `IMPROVEMENT-BACKLOG.md` — **не правит** кодер/тестер (закрытие — форман; учтены в
  `ACCOUNTING_PATHS` boundary-теста).

### 2.2. Границы (запрещено)

- Ядро 03/07/12/15 и П1–П2; любые другие занятия/ноутбуки; `figures/runner.py`, `figures/restyle*.py`,
  `figures/palette.py`, `figures/build.py`, `figures/viz/build_preview.py`, `TOOL_FILES`, `course_viz/**`,
  `env/**`, `design/**`, `site/**`, `tests/viz-figures-config.json` — byte-equal базе.
- Фигуры/манифесты/интеракт других занятий и прочие SVG l02 (`figures/l02/**` кроме
  `JNAjYPDtFpqr-{light,dark}.svg` и `manifest.json`) — byte-equal.
- `reports/viz-figures.json` и `figures/viz/preview.html` руками не править — только генераторы.
- Числа в отчётах — только из вывода кода/сборки.
- Не ослаблять VIS-1…VIS-183: число test-функций стражей не уменьшается, детекторы остаются.
- Общий `plot_pvalue_cdf` (используется z/t/MW/boot/check-фигурами) не меняется; outputs ноутбука не меняются.

## 3. Инварианты

**VIS-185 (фигура).** `figures/l02/JNAjYPDtFpqr-{light,dark}.svg`: (a) aspect (viewBox w/h) ∈ [2,9; 3,1] в обеих
темах (факт 3,0024; viewBox 1624,16×540,96 pt), прежний aspect 1,7437 тоже был в D3 (1,8 ± 0,1), поэтому
`aspect_non_d3.static` не растёт; (b) `min(font-size)` ≥ 13,0 (факт 21,143) и VIS-6 (`max × 900 / viewBox_width`
≥ 13; факт 13,018); (c) 3 оси и 3 легенды; каждая легенда вне `clipPath`-осей, внутри viewBox, тексты не
налезают (`test_VIS17.geometry_problems` == []), наборы подписей легенд == `WANT_LEGENDS['JNAjYPDtFpqr']`
(VIS-181 не ослаблен); (d) на слайде 02-19 (`text`-раскладка, 1 фигура, `text_chars` 432) фигура занимает
≥ 60 % ширины тела (факт 1421,3 / 1824 = 77,9 %) и 55 % высоты (473,4 px); рендер min-кегля при 1280×900
≥ 10,0 CSS px (факт 12,33; было 5,42); fill-нижняя граница 473,4/860,8 = 0,55 ≥ 0,5; (e) в данных сборки
`figure_aspects[0] == 3,0024`, `figure_min_fonts ≥ 13,0`; слайд 19 остаётся `text/1/432`, колода 02 — 28
слайдов, layouts корпуса 161/297/32/19 (509), герои 19 (χ² среди них нет), `_recompute_layouts` == данным,
`_layout_problems` == [], deck-digest 02 изменился только source χ²-ячейки (с базовым source == эталону
dd16765). Детекторы: суженный viewBox → вне D3/геометрия; `font-size: 12` → красный; подмена подписи
легенды → красный; легенда, сдвинутая внутрь осей → красный.

**VIS-186 (перевыгонка, эталоны, храповик, границы).** (a) l02-манифест свежий (`_manifest_ok`,
`_verify_lesson == []`, `notebook_sha256` = sha ноутбука, `cache_key` = пересчёт; `tool_sha256`/
`requirements_sha256`/`docker_image_id` прежние); изменились sha ровно `JNAjYPDtFpqr` light+dark (NEW_FIG),
прочие 23 записи figures и interact byte-equal базе `e0466f4e`; манифесты 23 других занятий byte-equal.
(b) `reports/viz-figures.json`: sha == REPORT_SHA, fingerprint == пересчёту == REPORT_FP, totals как в VIS-30
(212/206/6/35/400/25/1262/23), violations: `aspect_non_d3.static == 140`, interact 375, foreign_color 40/42,
kegel 0/0, missing_paragraph 0, duplicate_static_interact 9; `lessons.l02.aspect_non_d3` равен базе;
`figures/viz/preview.html` == `build_preview.render()`, sha == PREVIEW_SHA, `preview_problems == []`.
(c) база: `after == 'VIS-24'`, violations == отчёту, `ratchet_problems == []`, sha == BASELINE_SHA; пилотная
база byte-equal базе. (d) Реестр: 502 уникальных rx, блок `VIS-24` (4 rx) перед `VIS-18` (хвост `[-1]=VIS-18`,
`[-2]=VIS-24`, `[-3]=VIS-23`, `[-4]=VIS-29`, `[-5]=VIS-30`), `FROZEN` = 439 без `VIS-24`; `test_ENV01E` зелёный.
(e) Границы: дифф VIS-24 ⊆ разрешённых путей (whitelist test_VIS24.ALLOWED_RX); замороженные файлы и ядро
byte-equal; в ноутбуке 02 изменена только source-ячейка `JNAjYPDtFpqr` (sha VIS-24), diff-ключи == `{source}`,
outputs/execution_count/metadata не тронуты, прочие ячейки byte-equal; ADR 0047 — факт VIS-24, ревизия 23;
tests/README упоминает test_VIS24. (f) VIS-1…VIS-183 не ослаблены: наборы test-функций изменённых стражей
⊇ базы, детекторы живы.

## 4. План

1. Спека (этот файл) + блок реестра VIS-24 + слои test_AI_core.
2. Правка source ячейки `JNAjYPDtFpqr` (JSON-модель, CRLF); перевыгонка l02 (системный Python 3.13, Docker,
   короткий TEMP).
3. Штатная пересборка отчёта, превью, базы.
4. Обновление пинов (реестр 502, хвост, sha/fp/preview/baseline/after, source sha, манифест l02), новый
   `tests/test_VIS24.py`.
5. ADR 0047 (факт), tests/README, отчёты ролей, цикл; коммиты `VIS-24: …`; `git push origin main`.
6. Скриншоты слайда 02-19 обеих тем (`site_out/vis24-shots/`, Chrome headless) и прогоны: `test_VIS24`,
   `test_VIS25 -m "not slow and not aggregator"`, `test_VIS30`, `test_VIS29`, `test_VIS23`, `test_VIS17
   -m "not slow and not aggregator"`, `test_VIS18 -m "not slow and not aggregator"`, `test_ENV01 -k ENV01E`,
   `test_VIS22 -m "not slow and not aggregator"`, `test_VIS07 -k "not verify"`, `test_VIS16 -m "not slow and
   not aggregator"`, `test_VIS26*.py`, `test_VIS27`, сборка сайта.
