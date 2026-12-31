# ADR 0062 · Teacher-ноутбук «аналитик в ноутбуке»: проверки на сборке, PNG, ссылки на сайт

**Статус:** принято · **Дата:** 2026-12-31 · **Связи:** ADR 0058 (`practice-skeleton/4`), 0060 (кейс предоплаты),
0053 (оценивание), 0043 D3 (рубрики); спека `specs/P1-07.md` (§3, §4.2, §6; инварианты I1, I2, I5, I6),
решения lead В-1…В-10. **Код:** `practice-kit/kit/{build,schema,validate,refs}.py`, `practice-kit/kit/refs.toml`,
`env/practice.py`, `practice-kit/skeletons/p1-clt-delta/skeleton.toml` (`checks_mode = "build"`).
**Тесты:** `tests/test_P1_07_kit.py` (I5), `tests/test_P1_07_teacher.py` (I1, I2, I6).

## Контекст

Заказчик посмотрел teacher-сборку П1 и сказал: «Сделал просто как сервис — ассёрты и принты. Это должен быть
полноценный разбор с решением: как будто реально обычный продуктовый аналитик решает это в своём ноутбуке,
попутно описывая текстом, что он делает». В сборке на `practice-skeleton/4` (ADR 0058) teacher состоял из
открывателя шага, скрытой формы с эталоном (`# @title`), ячейки `role: check` с ассёртами против
`data/truth.json`, `<details>Рубрика модуля</details>` и `<details>Разбор</details>` (с абзацем обсуждения).
Это три дефекта формата:

1. **Проверяемость показывалась студенту как «сервис».** `check/<шаг>.py` — ассёрты для сборки, а не
   объяснение; в ноутбуке они занимали ячейку и печатали `print("K1: … проверены")`, как и эталоны.
2. **Выводы не поддерживали `display_data`.** `exec_cell` ловил только `stream` и текстовый
   `execute_result`; фигур (PNG) в teacher не было вовсе — «график» K2 был SVG-строкой в stdout.
3. **Ссылки вели на id ячеек лекции** (`l02-delta-method`, `PsZii5EdGQID`) — нечитаемые имена, которые
   на сайте не открываются: у заголовков нет якорей, `cell-id=` индекса ячейки нестабилен.

## Решение

### D1. Проверки шага исполняются на сборке (`checks_mode = "build"`), в тетрадь не попадают

`skeleton.toml` схемы `/4` получает необязательное поле `checks_mode` (`schema.CHECKS_MODES = ("cells", "build")`,
по умолчанию `"cells"` — прежнее поведение П2–П7 и любых других каркасов). `build.py` после ячеек шага
исполняет `check/<шаг>.py` в том же `ns` (отдельный `exec` с `compile`, stdout в `StringIO`), не записывая
результат в ноутбук. Успех → `manifest.json.checks[<шаг>] = {"ok": true, "names": [...], "sha256": <sha256
check-файла>}` и строка `report.md` «проверки: 5/5 ok». Падение ассерта → `BuildError("<шаг>: проверка
<name>: …")`, где `<name>` — имя машинной проверки из сообщения ассерта (`"<name>: …"`); комплект не
записывается. Ассерт-имена уже совпадают с `step.machine_checks` — новый протокол проверок не вводится.

Почему так: проверка — часть валидации сборки (как и была), а не учебный текст; teacher должен читать как
человеческий разбор (слова → код → чтение результата), без «сервисных» ячеек. Реестр чисел (`publish`),
`check/*.py` и `manifest.checks` сохраняют проверяемость и усиливают её: sha проверок теперь записан в
манифесте. Вариант «оставить check-ячейки, но свёрнуть» отклонён: заказчик прямо назвал их «сервисом», а
свёрнутая ячейка всё равно остаётся ячейкой с ассёртами.

Следствие для валидатора: у `/4` `check/<шаг>.py` по-прежнему обязателен в каркасе (валидатор проверяет
имена проверок и файл), но в ноутбуке ячеек `role: check` нет. В `env/practice.py` роль `check` в `/4`
остаётся допустимой (не обязательной): student-деривация от неё не зависит (она удаляет все teacher-only
ячейки); студент = 4 открывателя + `# Решение` + 3 пустых code = 8 ячеек — без изменений.

### D2. `exec_cell` отдаёт `display_data`: matplotlib → PNG, `IPython.display` → Markdown/HTML

В `ns` инъецируется `display(obj)`. `display(Figure)` и фигуры matplotlib, оставшиеся открытыми после
ячейки (`matplotlib._pylab_helpers.Gcf`; в P1-07 §6 имя `_pylab_states` — в matplotlib 3.10 модуль
называется `_pylab_helpers`, поддерживаются оба), → `display_data {image/png: b64, text/plain: repr(fig)}`.
Backend принудительно Agg; `plt.show()` под ним не предупреждает и не печатает. `IPython.display.Markdown`
→ `text/markdown`, `HTML` → `text/html`; прочее → `text/plain` (`DataFrame.to_string()` как раньше).
Фигура закрывается после кодирования, чтобы следующая ячейка её не переотдала. Порядок выводов — порядок
печати и `display` (накопленные `stdout`/`stderr` сбрасываются в момент `display`). Без `display` и без
фигур выводы прежние: `stderr → stdout → execute_result` — байты П2–П7 не меняются.

Ширина PNG гарантируется движком: если `figwidth × dpi < 1200`, `savefig` вызывается с `dpi =
ceil(1200 / figwidth)`; так `plt.plot` с фигурой по умолчанию даёт 1203 px (I6: ≥ 1200 px). Почему PNG:
портативен (GitHub, Jupyter, VS Code, «Лекторий»), в отличие от inline-SVG/HTML; обе темы — решение
wave 2 (светлый фон PNG читается в тёмной теме). `visual-design` (заголовок-вывод, оси с единицами)
применяется к содержанию фигур в wave 2, не к движку.

### D3. Ссылки на лекцию: `{{ref.<id>}}` → якорь сайта, резолвер и `kit/refs.toml`

`kit/refs.toml` — таблица `[refs.<id>]` `{lecture, heading}` для семи разделов лекции 02: `delta-example`,
`delta-between-groups`, `delta-table`, `delta-conditions`, `delta-mistakes`, `ni-test`, `mde`. `heading` —
точный текст ATX-заголовка лекции (его добавляет wave 0: `#### …`). В текстах — `{{ref.<id>}}` (в прозе,
внутри markdown-ссылки `[…]({{ref.id}})`); `build.render` заменяет его на
`https://alberelloo.github.io/Design_and_Analysis_of_Experiments-AITH-2027/course-1/l02/#<slug>`.

`kit/refs.py::slug()` — копия алгоритма `pymdownx.slugs.slugify(case="lower")` (NFC, strip, lower, удаление
`[^\w\- ]`, пробел → `-`), которым сайт считает `toc.slugify` (`site/build_site.py`, wave 0 + `unicode:
true`). Никакого «схлопывания» дефисов pymdownx не делает: «MDE & sample size calculation» →
`mde--sample-size-calculation` (в устаревшем `site_out` было `mde-sample-size-calculation` — это старая
сборка). Тест сверяет с реальным pymdownx, если тот установлен.

**Хук mkdocs-jupyter (находка волны 0).** `toc.slugify` действует только на markdown-страницы: id
заголовков ноутбуков назначает mkdocs-jupyter своей ASCII-функцией (`mkdocs_jupyter.convert.slugify`:
NFKD + ascii-ignore — кириллица из id исчезает), а `nbconvert.filters.strings._convert_header_id`
percent-кодирует результат. Одной правки `toc.slugify` мало. `site/unicode_slugs.py` (копируется в
`site_build/hooks/unicode_slugs.py`, подключается в `hooks:` после `img_alt`) на `on_config` подменяет
`mkdocs_jupyter.convert.slugify` на pymdownx-эквивалент и `_convert_header_id` — на вариант без
percent-кодирования; получаются те же id, что считает `kit/refs.py::slug` (включая
`non-inferiority-tests-тест-не-меньшей-эффективности`). Кэш `.cache/mkdocs-jupyter` хук не учитывает:
после изменения хука его нужно очистить, иначе в HTML останутся старые id. Из 22 чисто-латинских
заголовков курса изменился только MDE (см. выше); смешанные/кириллические заголовки получают
кириллические id — это и есть цель.

При сборке `refs.resolve` проверяет: id объявлен в `refs.toml`, заголовок есть в `lecture.ipynb` лекции
`lecture` (ATX-строка), иначе `BuildError` — ссылка не может вести в никуда. `validate.py` (без сборки)
проверяет только, что id объявлен. `check_markdown` дополнительно запрещает ссылку внутри строки таблицы
(`|…[...](http…)`) и маскирует URL, порождённые резолвером, перед сетевым детектором `enrich.check_text`
(иначе https-ссылка считается сетевым обращением). Почему сайт, а не «Лекторий»: только сайт даёт якорь
«как в Вики» (В-1); публикация сайта — отдельный шаг DoD. Fallback не нужен: текст ссылки называет
человеческое название раздела.

### D4. Макет шага: слова → критерии → части эталона → результат → разбор

`_assemble_v4` (только `/4`; П2–П7 собираются `assemble` без изменений) на каждый `case`:

1. `discussion` (видимый md): `text/<шаг>.md` + абзац `<шаг>.task` из блоков.
2. `discussion` (свёрнутый md): `<details><summary>Что проверивали</summary>` + `rubrics/<шаг>.md`
   (шапка «Критерий | Что нужно было сделать | Что не нужно | Средне» — В-7, wave 2).
3. `solution/<шаг>.py` режется по строкам `# %%` (`_split_solution`); текст после маркера — заголовок части
   (`### …`). Перед частью *k* — `discussion`: заголовок части + md-блок `<шаг>.n<k>` из
   `templates.toml`/`blocks.json` (нет или пуст — ячейки нет). Код части — `solution`, `metadata.practice.part
   = k`, тег `solution`, без `# @title` и без `cellView`/`source_hidden`. `env/practice.py` проверяет `part`:
   целое ≥ 1 и только у solution.
4. `discussion` (видимый md): `### Что получилось` + `<шаг>.discussion`.
5. `discussion` (свёрнутый md): `<details><summary>Разбор: где ошибаются и почему</summary>` +
   `text/<шаг>-notes.md` — файл необязателен (нет — ячейки нет); `validate.py` считает такой файл
   использованным и не ругается «файл не указан в skeleton.toml».

Все ячейки шага несут `metadata.practice.id = <шаг>` — по нему сборка исполняет проверку шага сразу после
его ячеек. Преамбула инструментов — `jupyter.source_hidden: true` (свёрнута в Jupyter). `context_blocks`
`/4` может включать `<шаг>.n<k>` (валидатор: часть `n<k>` допустима у `/4`). В `blocks.json` n<k> попадут
через `compose` в wave 2.

## Следствия

- Teacher П1 собирается без ячеек-проверок; `check/*.py` исполняются на сборке, их sha и имена — в
  `manifest.checks`; `report.md` — «проверки: 5/5 ok». Подмена `data/truth.json` → `BuildError`.
- `manifest.json` получает поле `checks` только при `checks_mode = "build"`; у П2–П7 манифест, отчёт и
  ноутбуки байт-в-байт прежние (`checks_mode` по умолчанию `cells`). Менять `enrich.py` нельзя без
  перегенерации `blocks.json` всех кейсов (его sha входит в `wrapper_sha256`), поэтому проверка `ref.*` в
  `enrich.validate_blocks` не добавлялась — неизвестный id ловит `refs.resolve` на сборке.
- `{{ref.*}}` разрешается только на сборке (заголовок проверяется по ноутбуку лекции); `validate` знает
  синтаксис и id. `check_markdown` не считает порождённые резолвером URL сетевым обращением.
- Волна 2 переписывает тексты/эталоны/рубрики под этот макет (n<k>, `# %%`, `-notes.md`, фигуры, ссылки);
  до неё часть тестов I1/I2/I6 — xfail с причиной «волна 2».
- Ссылки работают только после публикации сайта с якорями (В-1; `python site/build_site.py` → mkdocs
  build → gh-pages). До публикации текст ссылки называет раздел.
- Тесты: `tests/test_P1_07_kit.py` (I5: `manifest.checks` 5/5, sha, отрицательный тест с подменой ключа,
  `exec_cell` display_data ≥ 1200 px, порядок выводов, `# %%`, `part`, `role: check` в /4 допустим),
  `tests/test_P1_07_teacher.py` (I1, I2, I6).
