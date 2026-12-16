# ENV-34e-b — стенд «Лектория» читает материалы читки из репозитория экспорта (отчёт кодера)

Спека: `specs/ENV-34e.md` §C (стенд, E3), §D (совместимость), инвариант **ENV-163**; `specs/ENV-34.md` §E (E3).
Границы: `site/build_site.py`, `env/build.py`, `tests/test_ENV34e_b.py`, этот отчёт. Исходники курса, кит,
`figures/`, `env/js/**`, `tests/test_ENV01.py` не менялись.

## 1. Что сделано

| Файл | Что в нём |
|---|---|
| `site/build_site.py` | CLI `--source source\|repo` (по умолчанию `source`) и `--reader <dir>` (или `COURSE_READER_DIR`); классы `ReaderCourse` и `ReaderSource`; в `Lesson` добавлены `figures_dir`/`bank_dir`; `main` выбирает источник материалов. Существующие функции (`collect`, `build_pages`, `build_lesson`, `build_config`, …) не изменены (инвариант `test_ENV01E_build_site_functions_unchanged`). |
| `env/build.py` | `_figures_dir(lesson)`: фигуры занятия из `figures/<slug>/` исходников или из `figures/` item-каталога читки; `_load_figures`/`_load_interact`/`_figures_manifest` читают корень фигур занятия; блоки M1–M7 — из `course_dir.blocks_path` (в repo — `lectures/README.md`, иначе `PLAN.md`); банк разминки — из `lesson.bank_dir` (в repo — `bank/` читки, иначе `course/bank`). |
| `tests/test_ENV34e_b.py` | ENV-163: экспорт в tmp → сборка `--source repo` копией кода стенда с аудитом `open`; совпадение бандла для лекций; ссылки; подмена файла и удалённый `export.json`; `--source source`; `--source repo` без `--reader`. |
| `reports/coder-ENV-34e-b.md` | Этот отчёт. |

Только stdlib (`argparse`, `importlib.util`); новых зависимостей нет. Коммит: `ENV-34e-b: стенд читает экспорт
репозитория читки`. Хеш — в ответе кодера / `git log -1`.

## 2. Как работает `--source repo`

1. **Аргументы.** `python site/build_site.py --source repo --reader <dir>`; без `--reader` берётся
   `COURSE_READER_DIR`; нет ни того, ни другого — rc 2 с сообщением. Без `--source` — прежний `source`.
2. **Сначала `verify`.** `ReaderSource.verify()` импортирует `practice-kit/kit/export.py` из **кода стенда**
   (`ROOT / practice-kit / kit / export.py`, `importlib.util.spec_from_file_location`) и вызывает `verify(reader)`.
   Ошибки печатаются в stderr как `ОШИБКА <путь>: <причина>` + итог, сборка завершается rc 1 **до** очистки
   `SITE_BUILD_DIR` и до чтения материалов — бандл не строится, прежний каталог сборки не трогается.
3. **Материалы только из читки.** `ROOT` (корень материалов для существующих функций) переключается на
   `<reader>`; корень кода стенда сохраняется в `code_root` (из него копируются `site/extra.css`,
   `site/img_alt.py` и загружается `env/build.py`). Занятия собираются из `items` `export.json`:
   лекции `01…17` — `lectures/<NN>/`, практики `П1…П7` — `practices/<ПN>/`; `Lesson.rel` — `lectures/01`,
   `practices/П1` (относительно читки); у занятия `figures_dir = <item>/figures`, `bank_dir = <reader>/bank`.
   `ReaderCourse` подменяет для `build_pages`/`build_config` каталог курса: `README.md` → `lectures/README.md`,
   `bank/` → `<reader>/bank`, `blocks_path = lectures/README.md`. Главная страница сайта — `README.md` читки.
4. **Ссылки.** `REPO`, `GITHUB_TREE`, `GITHUB_BLOB`, `COLAB` переключаются на `export.json.source.repo`
   (репозиторий читки), поэтому «Исходник на GitHub», Colab и относительные ссылки R3 ведут в него, а не в
   исходный репозиторий. Снимки README/ноутбуков содержат ссылки исходного репозитория на папки занятий
   (`.../tree/main/1.%20Дизайн…/<NN>. …`) и на `docs/NUMBERING.md`; после `build_pages` `ReaderSource.rewrite_docs`
   обходит страницы `docs/**` (`.md`/`.ipynb`) и переписывает: ссылку на папку занятия → страницу стенда
   (`page_link(from_page, lesson.page)`, для `.ipynb` — URL-форма каталога), ссылку на папку курса/README курса →
   страницу курса, остальные пути — в URL репозитория читки с пересчётом пути (`bank/…`, `lectures/README.md`,
   `lectures/<NN>/…`, `practices/<ПN>/…`, `figures/` item, `docs/…` → корень читки). В итоге в 51 странице
   стенда нет ни одного упоминания `github.com/Alberelloo/Hypothesis-Testing-Course`.
5. **Защита каталога.** Дополнительно к `check_out_dir`: если `SITE_BUILD_DIR` пересекается с каталогом читки
   (равен ему, внутри него или его предок) — отказ rc 2, чтобы не удалить/не засорить репозиторий читки.
6. **`source` не изменился.** `collect()`, константы и ветка `source` прежние; полная сборка `python site/build_site.py`
   побайтно совпала с базовой (0 различий в 1772 файлах `site_build/`) и печатает `lessons: 24`,
   `env: lessons 24, slides 494`.

## 3. Доказательство независимости от исходников

Тест `test_env163_repo_build_reads_only_reader`:
- во временный `sandbox/code` копируется **только код стенда**: `site/` (`build_site.py`, `extra.css`, `img_alt.py`),
  `env/` и `practice-kit/kit/export.py`. Ни каталога курса, ни `figures/`, ни `PLAN.md`, ни
  `practice-kit/{skeletons,cases,domains,out}`, ни `tests/` в песочнице нет;
- `build_site.py` из песочницы запускается с `--source repo --reader <экспорт>` (экспорт — полный, во временном
  каталоге из клона HEAD, без `.git`) под обёрткой с `sys.addaudithook`: пишутся все события `open`;
- результат: rc 0, `lessons: 24`, `env: lessons 24, slides 492`, `verify: OK … предметов 33, файлов 1625`,
  в `env/manifest.json` — 17 лекций и 7 практик `1.01…1.17`, `1.П1…1.П7`, блоки `M1…M7`;
- аудит: среди всех открытых путей (≈7 тыс. событий) **ни одного** под исходным `ROOT`; читались именно
  материалы читки (`README.md`, `lectures/README.md`, `lectures/01/lecture.ipynb`,
  `lectures/01/figures/manifest.json`, `practices/П1/practice.ipynb`, `bank/index.md`) и код стенда
  (`site/build_site.py`, `env/build.py`, `practice-kit/kit/export.py`).

Детекторы (`test_env163_tampered_export_stops_build`, `test_env163_missing_export_json_stops_build`):
- дописан байт в `lectures/01/lecture.ipynb` → `python -m practice_kit verify` rc 1 (`sha256 не совпал`),
  `build_site --source repo` rc 1, в stderr `ОШИБКА … sha256 не совпал`, каталог сборки не создан;
- удалён `export.json` → verify rc 1 и сборка rc 1 с `export.json` в stderr, каталог сборки не создан.
- `--source repo` без `--reader` и без `COURSE_READER_DIR` → rc 2.

## 4. Сравнение бандлов `source` и `repo`

Прогон (Docker `course-tests`, материалы — один и тот же коммит):

| | source | repo |
|---|---|---|
| `env: lessons, slides` | 24, 494 | 24, 492 |
| файлов в `site_build/env/` | 1719 | 1701 |
| блоки `manifest.blocks` M1–M7 | M1…M7 | те же, побайтно равны |
| лекции `01…17`: `data/l*.json`, `notes/l*.json`, `notebooks/l*/**`, `figures/l*/**` | — | **равны побайтно** |
| статика `env` (`*.html`, `css/`, `js/`, `vendor/`) | — | равна побайтно |

Допустимые расхождения (и только они):
1. **Провенанс** `lesson.folder` в `env/manifest.json`: было `1. Дизайн и анализ экспериментов/<NN>. …` →
   стало `lectures/<NN>` / `practices/<ПN>`. Это единственное различие для 17 лекций.
2. **Материалы практик — не «те же»**: `export` пересобирает практики китом (другие `practice.ipynb`,
   другие `data/`, `handout/`), а фигуры практик не экспортируются (манифесты `figures/p*` устарели, см.
   `reports/coder-ENV-34e-a.md` §5.1), поэтому `figures/p1…p7`, которых в `repo` нет. Соответственно различаются
   `data/p*.json`, `notebooks/p*/**`, `figures/p*/**`, `handout/p*/**`, `env/bank/*` (разминки, на которые
   ссылаются практики кита) и практические записи `manifest.json`. Тест проверяет, что **все** различия деревьев
   лежат только в этих местах и `manifest.json`.

Страницы сайта: 24 страницы занятий различаются только переписанными ссылками (источник/Colab → репозиторий
читки, ссылки на занятия → страницы стенда); страницы банка (`course-1/bank/**`) побайтно совпали с source.
Ссылки «Исходник»/Colab в repo-страницах: `…/Design_and_Analysis_of_Experiments-AITH-2027/tree/main/lectures/06`
и `colab.research.google.com/github/…-AITH-2027/blob/main/practices/П1/practice.ipynb`; в `bank/index.md`
ссылка на семинар — `../p1.ipynb`.

Замечание: markdown-ячейки в данных «Лектория» (`env/data/*.json`) — это снимок ноутбуков как есть; ссылки
внутри них стенд в env-бандле не переписывает (в source-бандле они те же), иначе «те же материалы» перестали бы
совпадать побайтно. Переписываются страницы MkDocs-сайта, «Исходник» и Colab.

## 5. Прогоны

Окружение — Docker `course-tests:latest` (Python 3.12.16, пины `tests/requirements-tests.txt`, numpy 2.5.5), как
закреплено в `docs/PROGRESS.md`; локальный Python 3.13/numpy 2.3.5 не совпадает с записанными
`notebook_sha256` практик, и предохранитель г (`export` rc 1) срабатывает ожидаемо.

- `python site/build_site.py` (source) — rc 0: `lessons: 24`, `playbook pages: 5`, `bank pages: 9`,
  `env: lessons 24, slides 494`; вывод `site_build/` побайтно равен базовому.
- `python site/build_site.py --source repo --reader <экспорт>` — rc 0: `verify: OK … предметов 33, файлов 1625`,
  `lessons: 24`, `env: lessons 24, slides 492`.
- `pytest tests/test_ENV34e_b.py -q -m "not slow"` (Docker) — **7 passed** (94.72 s).
- `pytest tests/test_ENV34e.py tests/test_ENV34e_b.py tests/test_ENV01.py tests/test_ENV26.py -q -m "not slow"`
  (Docker) — **58 passed, 1 skipped, 1 deselected** (257.78 s). Прогон выполнен до коммита (рабочее дерево):
  после коммита новые файлы попадут в diff `base..HEAD`, и `test_ENV01E_diff_within_whitelist` потребует
  строки белого списка из §6 — они не добавлены, так как `tests/test_ENV01.py` вне границ задачи.

## 6. Белый список `tests/test_ENV01.py` (файл не менялся)

После коммита `test_ENV01E_diff_within_whitelist` увидит два новых файла; в `ALLOWED_RX` нужны строки (рядом с
блоком ENV-34e-a, строки 687–690):

```python
    r"^tests/test_ENV34e_b\.py$",
    r"^reports/coder-ENV-34e-b\.md$",
```

`site/build_site.py` и `env/` уже покрыты строками `^site/build_site\.py$` и `^env/`. Чужие строки не правил.

## 7. Что осталось для 34e-c

- `site/publish_reader.py` (stdlib + git): публикация экспорта в SHA-256 AITH-2027 одним коммитом
  `Publish <source.commit>`, замена `main` целиком; проверка клона (`verify` rc 0 + `build_site --source repo`
  rc 0) и тест ENV-165.
- Переключение CI/Pages на клон публичного репозитория (`--source repo --reader <клон>`); `--source source`
  остаётся локальным. Стенду по-прежнему нужен код `practice-kit/kit/export.py` (для `verify`) и `site/`,
  `env/` — материалы берутся только из клона читки.
- Решение по фигурам практик: манифесты `figures/p*` устарели относительно сборок кита, `export` их
  пропускает (34e-a §5.1) — без перегенерации интерактив/фигуры практик в читке отсутствуют.
- Возможный вопрос к спеке: переписывать ли ссылки исходного репозитория внутри markdown-ячеек самого
  «Лектория» (`env/data/*.json`). Сейчас они остаются снимком (для лекций бандл совпадает с source побайтно);
  сайт и ссылки «Исходник»/Colab переписаны.
