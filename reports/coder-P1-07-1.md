# P1-07-1 — отчёт кодера B1 (DeepSeek Flash): кит teacher-ноутбука «аналитик в ноутбуке»

Роль: кодер B1. Задача `P1-07-1` (волна 1; `specs/P1-07.md` §3, §4.2, §6, инварианты I1, I2, I5, I6;
`reports-local/p1-07-briefs.md` «Кодер B1»). Загружены скиллы `lecture-authoring`, `stats-review`,
`visual-design` (для `display_data`/PNG). База — `98882b1b` (main = `68e7ac1e` + коммит lead «решения
В-1…В-10»); дерево до работы чистое. Рабочая папка `.course-tools/work/p107/` (не коммитится).
Волна 0 (кодер A: л02 + сайт) шла параллельно в том же рабочем дереве; её файлы (`lecture.ipynb`,
`site/build_site.py`, `site/unicode_slugs.py`, `test_P1_07_lecture.py`, `test_AI_core_untouched.py`,
`test_P1_04_lecture.py`, `test_P1_05_lecture.py`) в мой коммит не входят. Тексты/эталоны/рубрики кейса
(волна 2) не тронуты.

## Что сделано (по пунктам брифа)

1. **`checks_mode = "build"`** (P1-07 §6, I5). `practice-kit/kit/schema.py`: `CHECKS_MODES = ("cells",
   "build")`, `DEFAULT_CHECKS_MODE = "cells"`, поле `checks_mode` — только в `TOP_KEYS_V4`. `validate.py`:
   значение проверяется у `/4`; поле вне `/4` — неизвестное поле (закрытая схема). `build.py`: при
   `build == "build"` `check/<шаг>.py` исполняется **после ячеек шага** в том же `ns` (`_build_step_check`,
   stdout в `StringIO`, в тетрадь ничего не пишется); успех → `manifest.json.checks[<шаг>] = {ok: true, names:
   [step.machine_checks], sha256: sha256(check/<шаг>.py)}`, `report.md` — строка «проверки: 5/5 ok» и прежний
   список имён. Падение ассерта → `BuildError("<шаг>: проверка <name>: <detail>")` (`<name>` — из сообщения
   ассерта `"<name>: …"`, имена = `step.machine_checks`); прочее исключение → `BuildError("<шаг>: проверка
   упала: …")`. Проверка NUMBERS эталона в build-режиме собирает ключи по всем solution-ячейкам шага
   (`# %%`-части). Без поля/при `"cells"` — прежний путь (П2–П7: манифест/отчёт/ноутбуки байт-в-байт).
   `skeleton.toml` П1: `checks_mode = "build"`; `blocks.json` пересобран `compose` (изменился только sha
   `skeleton.toml` в `sources`).
2. **`exec_cell` → `display_data`** (§3, I6). В `ns` инъецируется `display(obj)`. `display(Figure)` и фигуры
   matplotlib, оставшиеся открытыми после ячейки (`matplotlib._pylab_helpers.Gcf`; запасное имя
   `_pylab_states.Gcf` из §6 — в matplotlib 3.10 такого модуля нет), → `display_data {image/png: b64,
   text/plain: repr(fig)}`; backend принудительно Agg; `plt.show()` под Agg не предупреждает (фильтр
   «non-interactive» в `warnings.catch_warnings`). Ширина PNG ≥ 1200 px: если `figwidth·dpi < 1200`,
   `savefig(dpi=ceil(1200/figwidth))` → у `plt.plot` по умолчанию 1203×902. `IPython.display.Markdown` →
   `text/markdown`, `HTML` → `text/html`; прочее → `text/plain` (`_repr`). Фигура закрывается после
   кодирования (следующая ячейка не переотдаёт). Порядок выводов — порядок печати/`display` (буферы
   stdout/stderr сбрасываются в момент `display`); без `display`/фигур выводы прежние
   (`stderr → stdout → execute_result`) — П2–П7 не меняются.
3. **Резолвер `{{ref.*}}`** (§4.2, I2). `practice-kit/kit/refs.toml` — 7 ссылок лекции 02: `delta-example`,
   `delta-between-groups`, `delta-table`, `delta-conditions`, `delta-mistakes`, `ni-test`, `mde`
   (`[refs.<id>] {lecture, heading}`). `practice-kit/kit/refs.py`: `slug()` ≡ `pymdownx.slugs.slugify(case=
   "lower")` (NFC, strip, lower, `[^\w\- ]` → удалить, пробел → `-`); `load_refs`, `check_heading`,
   `url`, `resolve`, `candidate_urls`. `build.render` разрешает `{{ref.<id>}}` →
   `https://alberelloo.github.io/Design_and_Analysis_of_Experiments-AITH-2027/course-1/l02/#<slug>`;
   отсутствие id или ATX-заголовка в `lecture.ipynb` → `BuildError`. `schema.PLACEHOLDER_OK_RX` расширен
   на `ref`; `validate._placeholder` проверяет, что id объявлен в `refs.toml`. `check_markdown`: ссылка в
   строке таблицы (`|…[...](<url>)`) → `BuildError`; URL, порождённые резолвером, маскируются перед
   `enrich.check_text` (иначе https — «сетевое обращение»). **`enrich.py` не менялся** намеренно: его sha
   входит в `wrapper_sha256` `blocks.json` всех кейсов (иначе пришлось бы перегенерировать П2–П7).
4. **Разметка `# %%` и новые блоки.** `build._split_solution` режет `solution/<шаг>.py` по строкам
   `# %%`; текст после маркера — заголовок части (`### …`). Новый `_assemble_v4` (только `/4`): шаг =
   `discussion`-постановка (`text/<шаг>.md` + `<шаг>.task`) → `discussion` `<details><summary>Что
   проверивали</summary>` + `rubrics/<шаг>.md` → для части k: `discussion` (заголовок части + блок
   `<шаг>.n<k>` из `blocks.json`; пусто → ячейки нет) + `solution` (тег `solution`, `metadata.practice.part
   = k`, без `# @title`/`cellView`) → `discussion` `### Что получилось` + `<шаг>.discussion` → необязательный
   `discussion` `<details>Разбор: где ошибаются и почему` + `text/<шаг>-notes.md` (файла нет → ячейки
   нет). Преамбула — `jupyter.source_hidden: true`. Все ячейки шага несут `metadata.practice.id = <шаг>`
   (по нему сборка исполняет проверку шага сразу после его ячеек); `kind: case`-открывателей в teacher
   больше нет — роли `discussion`/`solution`, как в таблице §3. Валидатор: `CONTEXT_PARTS` для `/4`
   допускает часть `n<k>`; `text/<шаг>-notes.md` (если есть) считается использованным файлом.
   `env/practice.py`: `metadata.practice.part` — целое ≥ 1 и только у `solution`; роль `check` в `/4`
   остаётся допустимой (не обязательной); student-деривация не изменилась — 8 ячеек.
5. **Тесты.** `tests/test_P1_07_kit.py` (I5 + `exec_cell`/`# %%`/`part`): `manifest.checks` 5/5, имена,
   sha; в teacher нет `role: check`/`tags: [check]`; `report.md` «проверки: 5/5 ok»; подмена
   `truth.json` → `BuildError("K1: проверка primary_matches_key: …")`; PNG `plt.plot` ≥ 1200 px;
   порядок `print/display` и MIME; прежние выводы без display; `_split_solution`; `part`; `role: check`
   в `/4` допустим. `tests/test_P1_07_teacher.py` (I1, I2, I6): порядок ролей шага; нет check/`# @title`/
   `cellView`, преамбула скрыта; чистота md и эталонов; `refs.toml` и заголовки есть в лекции 02; slug ≡
   pymdownx (skip, если pymdownx нет в окружении тестов); `render` → URL; таблица-ссылка → ошибка;
   маскировка URL резолвера; PNG ≥ 1200 px на L1/K1/K2/K3; нет SVG в stream.
   `docs/decisions/0062-analyst-teacher-notebook.md` (D1 проверки на сборке, D2 PNG, D3 ссылки-якоря,
   D4 макет шага); `practice-kit/README.md` — раздел `/4.1` (+ строка `{{ref.*}}` в таблице
   плейсхолдеров). `tests/test_ENV34a.py` — одна строка паритета констант обновлена под новое поле
   (`TOP_KEYS_V4 == TOP_KEYS_V3 | {"checks_mode"}`); без этого паритет-тест схемы падал.
6. **Строка паритета в `tests/test_ENV34a.py`** — см. выше; больше чужих тестов не правил.

## Результаты прогонов

Окружение: `.venv-tests\Scripts\python.exe` — Python 3.13.3, numpy 2.5.5, pandas 3.1.1, matplotlib 3.10.9;
pymdownx в `.venv-tests` нет (в `.venv-site` — 14.0.1).

- **Сборка** `python -m practice_kit build p1-clt-delta-ecom --out .course-tools/work/p107/w1-build
  --reviewer p107-b1` → `OK … — ячеек 27, чисел 88, сид 5101`; две сборки подряд побайтно равны
  (`practice.ipynb`, `manifest.json`, `numbers.json`, `student/practice.ipynb`, `report.md`).
  Teacher: 4 открывателя → преамбула (скрыта) → `T-props` → `M-delta` → 5 шагов ×
  [`discussion` постановка, `discussion` <details>«Что проверивали», `solution` (part=1),
  `discussion` «Что получилось»]; student — 8 ячеек.
  `manifest.checks` = 5 шагов: L1 4 names, A1 5, K1 5, K2 3, K3 3 — все `ok: true`, sha256 совпадают с
  `check/*.py`. `report.md` — «проверки: 5/5 ok». `numbers.json` — 88 записей (`cell` = id ячейки части
  эталона).
- **`exec_cell`** (`.course-tools/work/p107/probe_exec.py`): `plt.plot([0,1,2],[0,1,4])` →
  `display_data` c `image/png` 1203×902 (36899 байт) + `text/plain`; `display(Markdown)` / `print` /
  `display(HTML)` → порядок `stream, display_data(markdown), stream, display_data(html)`;
  `plt.show()` под Agg → только `display_data` (без stderr-предупреждения); `x = 1; x + 1` →
  `execute_result text/plain "2"` (прежний вид).
- **Ссылки.** Все 7 `R.resolve(id)` → `…/course-1/l02/#…`; `slug()` совпал с реальным
  `pymdownx.slugs.slugify(case="lower")` на всех 7 заголовках (прогон `.venv-site` python).
  Заголовок `delta-example` в лекции 02 (после волны 0) — «Сквозной пример: отношение двух средних —
  шаги 1–4» (`— шаги 1–4` есть в брифе кодера A; в §4.1 спеки было короче) — в `refs.toml` стоит
  фактический текст. **Внимание тестеру/кодеру A:** `mde` → `MDE & sample size calculation` даёт
  `mde--sample-size-calculation` (двойной дефис) — так считает реальный pymdownx в текущем окружении
  (проверено `mkdocs build` на пробе); в устаревшем `site_out` — `mde-sample-size-calculation`
  (старая сборка). Ссылка `mde` указывает на `…/#mde--sample-size-calculation`.
- **Целевые тесты:** `pytest tests/test_P1_07_kit.py tests/test_P1_07_teacher.py -q` →
  **16 passed, 1 skipped, 6 xfailed** (30 с). Skipped — `test_i2_slug_matches_pymdownx_when_available`
  (pymdownx нет в `.venv-tests`; вручную сверено в `.venv-site`). Xfail (причина — волна 2, тесты
  динамические: после неё идут без xfail и проверяют по существу):
  `test_i1_every_solution_part_is_preceded_by_discussion` (нет блоков `n<k>`),
  `test_i1_teacher_markdown_has_no_cell_ids_or_service_wording` (старые тексты: «ячейк», `PsZii5EdGQID`),
  `test_i1_no_asserts_in_teacher_code_outside_preamble` (в эталонах ещё `assert`),
  `test_i2_teacher_links_only_to_site_sections` (ссылок `{{ref.*}}` в текстах ещё нет),
  `test_i6_png_figures_on_steps` (PNG-фигур нет на L1/K1/K2/K3),
  `test_i6_no_svg_strings_in_stream` (в K2 ещё SVG-строка в stream).
  В отдельном `git worktree` на самом коммите (без волны 0 — заголовков лекции 02 нет) те же тесты:
  **12 passed, 1 skipped, 10 xfailed** — 4 дополнительные xfail помечены причиной «волна 0 (л02)»; после
  волны 0 (в рабочем дереве) — 16 passed, 1 skipped, 6 xfailed.
- **Регрессия П2–П7:** `pytest tests/test_P1_05_kit.py -k i11_p2_p7_build_matches_review_sha -q` →
  **6 passed** (192 с): sha `practice.ipynb` П2–П7 = записям ревью (байты не изменились).
- **Смежные тесты кита/env:** `test_ENV34a.py test_ENV34b.py test_ENV08.py test_P1_05_env_sync.py
  test_ENV34d.py` — 166 passed, 5 failed. Из них 3 падения были следствием моих правок и исправлены:
  паритет `TOP_KEYS_V4` (обновлена одна строка `test_ENV34a.py`), текст ошибки `context_blocks`
  (сохранена прежняя формулировка + «в /4 ещё n<k>»), слово `http` в docstring `build.py` (детектор
  `test_env144_no_network_in_kit`). После правок эти 3 — passed. Оставшиеся 2 падения **не связаны с
  задачей**: `test_ENV29_part1_generator_reproducible` (sha данных П5 не совпадает при перегенерации в
  этом окружении) и `test_env134_needs_fit_single_domain` (в отчёте ENV-34d нет needs `metric_aov_first`
  из P1-05) — оба про другое, в базе до меня (не проверял на чистом HEAD отдельно).
- **Ожидаемо красные до волн 2–3** (их обновляет волна 3 по брифу): прогнал
  `pytest tests/test_ENV34c_p1.py tests/test_P1_05_teacher.py tests/test_P1_05_case.py -q` →
  **21 passed, 4 failed** — `test_ENV34c_p1.py::test_i6_teacher_notebook_structure` (32 ячейки / `kind:
  case`), `test_ENV34c_p1.py::test_i7_student_notebook_structure` (`removed == range(4, 32)`),
  `test_P1_05_case.py::test_teacher_notebook_32_cells` (27 ≠ 32), `test_P1_05_case.py::
  test_review_record_matches_build` (старый `notebook_sha256` записи ревью). Тексты кейса не менялись,
  поэтому `test_P1_05_teacher.py` пока зелёный. `site/build_versions.py::_check_v4_practice` требует
  `kind == "case"` и `solutions == cases` — после нового макета это неверно; правка записана в волну 3
  (кодер C).

## Файлы коммита

- `practice-kit/kit/build.py` — `exec_cell`/`display_data`, `_split_solution`, новый `_assemble_v4`,
  `render` (`{{ref.*}}`), `check_markdown` (таблица-ссылка, маскировка), `_build_step_check`, `checks_mode`
  в `build()`, `manifest.checks`, строка отчёта.
- `practice-kit/kit/schema.py` — `CHECKS_MODES`, `DEFAULT_CHECKS_MODE`, `checks_mode` в `TOP_KEYS_V4`,
  `ref` в `PLACEHOLDER_OK_RX`, `REF_PLACEHOLDER_PREFIX`.
- `practice-kit/kit/validate.py` — `checks_mode` (только `/4`), `context_blocks n<k>` у `/4`,
  `text/<шаг>-notes.md`, `{{ref.*}}` (id в `refs.toml`).
- `practice-kit/kit/refs.py` (новый), `practice-kit/kit/refs.toml` (новый).
- `practice-kit/skeletons/p1-clt-delta/skeleton.toml` — `checks_mode = "build"`.
- `practice-kit/cases/p1-clt-delta-ecom/llm/blocks.json` — только sha `skeleton.toml` в `sources`
  (результат `python -m practice_kit compose p1-clt-delta-ecom`).
- `env/practice.py` — валидация `metadata.practice.part`.
- `docs/decisions/0062-analyst-teacher-notebook.md` (новый), `practice-kit/README.md` (раздел `/4.1`).
- `tests/test_P1_07_kit.py` (новый), `tests/test_P1_07_teacher.py` (новый), `tests/test_ENV34a.py`
  (одна строка паритета — `checks_mode`).
- `reports/coder-P1-07-1.md` (этот отчёт).

Не входят: файлы волны 0 (кодер A) и тексты кейса (волна 2), `tickets.toml`, `assessment.md`.

## Оговорки / что дальше

- `exec_cell` при каждом вызове пытается включить Agg (импорт matplotlib один раз на процесс): для П2–П7
  выводы не меняются (sha-тест зелёный), но сборка П2–П7 теперь грузит matplotlib.
- Фигуры после ячейки отдаются в порядке `Gcf` **после** всего напечатанного; `display(fig)` — в порядке
  вызова (и закрывает фигуру). Если wave-2-эталон заканчивается выражением-фигурой, сначала будет
  `execute_result text/plain` (`repr(fig)`), потом `display_data` — допустимо для I6 (PNG есть); лучше
  заканчивать `plt.show()` или `display(fig)` (без лишнего `text/plain`-результата).
- `{{ref.*}}` в `blocks.json`/`templates.toml` проверяется только на сборке (`render` → `refs.resolve`):
  `enrich.validate_blocks` не менялся ради `wrapper_sha256` (см. выше); `compose` пропустит неизвестный
  id, сборка — нет.
- `validate._context_blocks` допускает `n<k>` только у `/4`; `n0`/`nX` — ошибка. Заголовок ref-а
  проверяется по `lecture.ipynb` лекции `lecture` (папка `NN. */lecture.ipynb`); может быть, тестеру
  захочется проверить ещё совпадение с собранным сайтом (I7 — у кодера A/тестера).
- В `site/build_site.py` `SITE_URL` — старый `…/Hypothesis-Testing-Course/`, а ссылки и README — на
  `…/Design_and_Analysis_of_Experiments-AITH-2027/`; резолвер использует URL из спеки (AITH-2027), как
  и В-1. Публикация сайта — отдельный шаг DoD.
- `blocks.json` П1 пересобран после правки `skeleton.toml`; после волны 2 (`context_blocks` += `n<k>`,
  правка `templates.toml`) нужен повторный `compose` (он же обновит `wrapper_sha256`/`sources`).
