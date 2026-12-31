# P1-07-0 — волна 0: лекция 02 + сайт (кодер A)

Основание: `specs/P1-07.md` §4.1, I7; `reports-local/p1-07-briefs.md` («Кодер A — P1-07-0»).
База сравнения — `9b1b2d99` (состояние л02 до волны 0); работа поверх `f050c309` (P1-07-1).

## Что сделано

### Лекция 02, `lecture.ipynb` (128 ячеек, nbformat 4.0, id в `metadata.id`)

Изменены ровно две markdown-ячейки (diff — 24 строки; CRLF и форматирование JSON сохранены):

| ячейка | id | что |
|---|---|---|
| 17 | `PsZii5EdGQID` | перед пунктом 2 (`2. **Non-inferiority Tests …**`) добавлен `#### Non-inferiority Tests (тест не меньшей эффективности)` и пустая строка. Пункты не менялись. **По решению lead** заголовок стоит по смыслу — перед пунктом 2; пункт 1 — `Superiority Tests`. `sha256(source)` = `f10b8aa03556a3b7b191b750c7152bfe77e73af5c62801645deef44173a9b2ae` |
| 32 | `l02-delta-method` | 5 жирных абзацев стали ATX `####` (текст прежний, после заголовка пустая строка); `<details>` → `<details open>`; вложенный `<details>` про `O_p(1)` остался закрыт. `sha256(source)` = `9553a1f731b135db85469ff9e729da68ca163b2d1b9454a51e0b95488dd284ae` |

Пять заголовков блока (в порядке текста):

1. `#### Сквозной пример: отношение двух средних — шаги 1–4`
2. `#### Эффект между группами`
3. `#### Таблица «Когда какой метод»`
4. `#### Где ошибаются`
5. `#### Условия применимости и проверка`

Нормализованный текст блока (заголовок → прежний `**X.**`, `details open` → `details`) побайтно равен базе
`9b1b2d99` (`git show`). Числа, формулы, таблица из 8 строк и остальной текст не тронуты.

### Сайт

- `site/build_site.py:659`: `slugify: !!python/object/apply:pymdownx.slugs.slugify {{kwds: {{case: lower, unicode: true}}}}`.
- **Находка волны 0: `toc.slugify` действует только на markdown-страницы.** Заголовки ноутбуков рендерит
  mkdocs-jupyter своей ASCII-функцией (`mkdocs_jupyter.convert.slugify`: NFKD + ascii-ignore — кириллица
  исчезает), а `nbconvert.filters.strings._convert_header_id` ещё и percent-кодирует результат. Поэтому добавлен
  `site/unicode_slugs.py`: он копируется в `site_build/hooks/unicode_slugs.py`, подключён в `hooks:` после
  `hooks/img_alt.py`; на `on_config` подменяет `mkdocs_jupyter.convert.slugify` на pymdownx-эквивалент и
  `nbconvert.filters.strings._convert_header_id` на вариант без percent-кодирования. Итоговые id совпадают
  с `practice-kit/kit/refs.py::slug` (pymdownx-семантика).
- **Кэш mkdocs-jupyter (`.cache/mkdocs-jupyter`) хук не учитывает**: после изменения хука кэш нужно очистить,
  иначе останутся старые id. Кэш очищен, итоговая сборка — cache miss по всем страницам; на чистом клоне
  кэша нет. Это записано в `specs/P1-07.md` §4.1 и `docs/decisions/0062-analyst-teacher-notebook.md` (D3).
- Сверка с базовой сборкой `98882b1b` (отдельный worktree): из 22 чисто-латинских заголовков курса 21 id
  совпал; единственное изменение — `MDE & sample size calculation`: было `mde-sample-size-calculation`,
  стало `mde--sample-size-calculation` (pymdownx не схлопывает дефисы; это же даёт `refs.py::slug` и
  `refs.toml` B1). **Согласовано с lead**: `mde--sample-size-calculation` — новое ожидание, legacy-якорь
  не нужен. Смешанные/кириллические заголовки теперь получают кириллические id — цель задачи.

### id новых заголовков в `site_out/course-1/l02/index.html`

| заголовок | id |
|---|---|
| Non-inferiority Tests (тест не меньшей эффективности) | `non-inferiority-tests-тест-не-меньшей-эффективности` |
| Сквозной пример: отношение двух средних — шаги 1–4 | `сквозной-пример-отношение-двух-средних--шаги-14` |
| Эффект между группами | `эффект-между-группами` |
| Таблица «Когда какой метод» | `таблица-когда-какой-метод` |
| Где ошибаются | `где-ошибаются` |
| Условия применимости и проверка | `условия-применимости-и-проверка` |

Дополнительно в HTML остались `id="mde--sample-size-calculation"` (см. выше), `id="mde"`.

### Сторож ядра и тесты

- `tests/test_AI_core_untouched.py`: слой `p107` — `P107_TASK = "P1-07-0"`,
  `P107_BASE = "9b1b2d99…"`, `P107_CELLS` (sha256 source ячеек 17 и 32). `_notebook_errors` принимает
  markdown-ячейку л02 только с зарегистрированным sha256; иначе прежние правила (`source изменён вне чисел`,
  `metadata изменён`, code-ячейка — только SEED и т.п.). Добавлены `test_p107_layer_is_registered_and_live`
  (изменены ровно [17, 32] относительно `P107_BASE`; sha; `core_files_errors(base, REPO, ["02"]) == []`) и
  `test_neg_p107_layer_detectors` (правка символа в зарегистрированной ячейке, metadata, чужая markdown-ячейка,
  code-ячейка — красные; чистая копия — зелёная).
- `tests/test_P1_05_lecture.py` приведён к новой базе `9b1b2d99` (128 ячеек): I3 — изменены ровно `[17, 32]`,
  якорь `gM_Ap0KwRdda` — 31, блок — 32; I1 — новые заголовки `####`, `<details open>`, sha блока = P1-07-0.
- `tests/test_P1_04_lecture.py` — обновлены sha блока, `<details open>`, якоря заголовков (следствие правки).
- Новый `tests/test_P1_07_lecture.py`: 6 заголовков ATX (5 + 1), пустая строка после каждого; нормализованный
  текст блока = базе `9b1b2d99`; `<details open>` снаружи и закрытый вложенный `<details>`; относительно базы
  изменены ровно ячейки 17 и 32; `site/build_site.py` настраивает `slugify` с `unicode: true`.

### Логи и результаты

- `python site/build_site.py` → rc 0: `lessons: 24`, `playbook pages: 5`, `bank pages: 9`,
  `env: lessons 24, slides 503` (лог: `.course-tools/work/p107/build_site.log`).
- `python env/build.py --check` → rc 0: `Итог: 24 из 24 ok` (лог: `.course-tools/work/p107/env_check.log`).
- `mkdocs build -f site_build/mkdocs.yml -d <abs>/.course-tools/work/p107/site_out` → rc 0,
  `Documentation built in 80.83 seconds` (лог: `.course-tools/work/p107/mkdocs_build.log`).
- `pytest tests/test_P1_07_lecture.py tests/test_P1_05_lecture.py tests/test_P1_04_lecture.py tests/test_AI_core_untouched.py -q`
  → **28 passed in 17.48s**.
- Совместимость с китом B1: `pytest tests/test_P1_07_teacher.py tests/test_P1_07_kit.py -q` →
  16 passed, 1 skipped, 6 xfailed (xfail — до волны 2, как ожидается).

### Файлы

- `1. Дизайн и анализ экспериментов/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb`
- `site/build_site.py`
- `site/unicode_slugs.py` (новый)
- `tests/test_AI_core_untouched.py`
- `tests/test_P1_04_lecture.py`
- `tests/test_P1_05_lecture.py`
- `tests/test_P1_07_lecture.py` (новый)
- `specs/P1-07.md` §4.1 (запись находки и нового ожидания id)
- `docs/decisions/0062-analyst-teacher-notebook.md` (D3: хук mkdocs-jupyter, кэш)
- `reports/coder-P1-07-0.md` (этот отчёт)
