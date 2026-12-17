# Отчёт кодера — VIS-01: ADR 0047 (черновик), `design/tokens.json`, генераторы токенов

**Задача:** VIS-01 (спека `specs/VIS-01.md`, база `dace30a`, ветка `vis-01-visual-language`).
**Статус:** реализация в границах спеки выполнена и проверена; **не закрыто — шаг Р.1 (docker)**: прогон л06,
переклей 24 манифестов и `--verify` не выполнены, потому что docker из сессии кодера недоступен (см. «Что не
сделано»). Манифесты намеренно **не** переклеены вручную.

## Что сделано

| Файл | Что |
|---|---|
| `design/tokens.json` | Новый, единственный источник: `version`, `themes.light`/`themes.dark` (по 30 имён — ровно переменные трёх блоков `app.css`), `color-scheme`, `system: dark`, `figure.light` (7 значений seaborn `whitegrid` + `plate-fills`), `palette.data` (4 цвета), `roles` (`figure.dark`, `mplstyle.light`, `mplstyle.dark`, `plotly.light`, `plotly.dark`, `extra.css`). Собран скриптом из `git show dace30a:env/css/app.css`, дубль «как в системе» == тёмной теме (assert). |
| `design/build_tokens.py` | Новый генератор, stdlib. Без флагов — запись; `--check` — ничего не пишет, rc=1, печатает `файл: что разошлось` (не больше 8 строк на файл). UTF-8 без BOM, переводы строк — как в текущем файле, новые файлы — LF, идемпотентен. API: `load_tokens`, `parse_palette_blocks`, `render_app_css` (in-place: только `--имя: значение;` в трёх блоках), `render_plotly_js` (регион `// @tokens:begin … // @tokens:end`), `render_mplstyle`, `render_palette_py`, `render_extra_css` (строка `/* @token: figure-bg */`), `render_all`, `check`. |
| `env/css/app.css` | В шапке — 2 строки о генераторе (разрешено Т.3); начиная с `:root,` байт-равен `dace30a` (57520 байт). |
| `env/js/plotly-theme.js` | Только маркеры региона вокруг строк 5–53 базы; голова, регион и хвост байт-равны `dace30a`. |
| `site/extra.css` | `#fff` → `#ffffff; /* @token: figure-bg */` (то же значение, каноническая запись). |
| `figures/style/dark.mplstyle` | Не менялся: вывод генератора байт-равен `dace30a`. |
| `figures/style/light.mplstyle` | Новый, вывод генератора: 7 ключей `sns.axes_style("whitegrid")` + шапка с ролями. Описательный файл — пайплайн фигур его не читает (в шапке сказано). |
| `figures/palette.py` | Новый, вывод генератора: `DARK_TEXT/DARK_MUTED/DARK_BORDER/DARK_PLATE/DARK_BG`, `THEME_TEXT`, `LIGHT_FILLS` с комментарием-источником у каждой константы. |
| `figures/restyle.py`, `figures/fix_dark_svg.py`, `figures/restyle_gif.py` | Литералы палитры убраны: `_load_palette()` грузит `palette.py` по пути `Path(__file__).with_name("palette.py")` через `importlib.util`; имена констант — атрибуты модулей (Т.4), тела функций не менялись. `restyle_gif.py` хранится с CRLF — правка на уровне байт, 217 CRLF-строк сохранены. |
| `figures/build.py` | Единственное изменение — `'figures/palette.py'` в `TOOL_FILES` (проверяется тестом). |
| `docs/decisions/0047-visual-language.md` | ADR 0047, черновик: Контекст · Решение D1–D7 · Альтернативы · Последствия · Инварианты · Риски · Что НЕ решается · Открытые вопросы · История ревизий. Числа с единицами — только со ссылкой (`reviews/visual-style/…`, ENV-, VIS-, ADR) или «оценка». |
| `tests/fixtures/vis-01-app-css-baseline.json` | Фикстура: разбор `dace30a:env/css/app.css` (30/30/30 пар). |
| `tests/test_VIS01.py` | 18 тестов: VIS-1 (4), VIS-2 (2), VIS-3 (5), VIS-22 (2), VIS-23 (4), VIS-24 (1); детекторы — на мутантах. |
| `tests/test_ENV01.py` | `ALLOWED_RX` + 8 regex (`^design/`, `site/extra.css`, ADR 0047, спека, тест, фикстура, отчёты, циклы); остальное уже покрыто `^env/`, `^figures/`. CRLF сохранён. |
| `tests/README.md` | Строка `tests/test_VIS01.py` в «Что уже есть». |

## Проверки (все числа — вывод команд)

| Что | Команда | Результат |
|---|---|---|
| Генератор = файлы | `python design/build_tokens.py --check` | rc=0, `design/tokens.json: OK` |
| Перенос байт-в-байт | `tests/test_VIS01.py::test_inv_3_vis3_transfer_is_byte_exact_vs_base` | app.css от `:root,` == dace30a; plotly-theme.js (голова/регион/хвост) == dace30a; dark.mplstyle == dace30a; build.py — одна вставка; light.mplstyle == `sns.axes_style("whitegrid")` (seaborn 0.13.2, системный Python) |
| Тесты задачи | `.venv-tests\Scripts\python.exe -m pytest tests/test_VIS01.py -q` | **14 passed, 2 skipped, 2 failed** (оба — ждут docker: VIS-23а, VIS-23г) |
| Тот же файл, системный Python (seaborn 0.13.2) | `python -m pytest tests/test_VIS01.py -k "transfer or check_subprocess or generated_parts"` | 3 passed |
| Набор критерия 8 | `pytest tests/test_ENV01.py tests/test_ENV28.py tests/test_ENV06.py tests/test_ENV10.py tests/test_ENV13.py tests/test_ENV20.py tests/test_ENV44.py tests/test_ENV51.py tests/test_ENV46.py -m "not slow" -k "not headless"` | **120 passed, 25 failed**: 24 × `test_ENV28b_verify_ok_without_rerun[*]` (docker), 1 × `test_env94…` (конфликт спеки, ниже) |
| Расширенный набор после правки потребителей | ENV-06/10/13/18/20/21/32/40/44/47/51/58/58b | 127 passed, 5 skipped, 1 xfailed, 8 failed, 8 errors — все красные: docker, `%TEMP%` песочницы, сеть/Chrome, отсутствие seaborn в `.venv-tests`, ENV-47 «манифесты не актуальны» (ждёт переклея) |
| Сборка сайта | `python site/build_site.py` | rc=0: lessons 24, playbook 5, bank 9, slides 494 |
| Границы | `git status` | все изменённые пути ⊆ «Разрешённые пути» спеки (VIS-24 зелёный) |

Skip с причинами: VIS-23(б) — `docker inspect course-tests:latest` → `permission denied … npipe:////./pipe/dockerDesktopLinuxEngine`; проверка light.mplstyle в `.venv-tests` — в нём нет seaborn.

## Что не сделано и почему

1. **Р.1 — прогон л06 и переклей манифестов (нужен docker).** В сессии кодера docker недоступен (именованный канал
   заблокирован песочницей, запросы одобрения отключены). По правилу спеки «Docker недоступен → не переклеивать
   вручную, эскалация» манифесты оставлены со старым `tool_sha256` (`534c61491adf…`), текущий хеш инструмента —
   `10ddff413d70…` (все 24 манифеста «STALE» для `--verify`). Команды для формана (по порядку, стоп при расхождении):
   ```powershell
   git show dace30a:figures/l06/manifest.json | Out-File -Encoding utf8 $env:TEMP\l06-manifest-before.json
   python figures/build.py --lesson 06 --force        # docker run course-tests:latest, ~ прогон л06
   # сверка: для каждой записи figures[*] манифеста — light_sha256/dark_sha256 «до» == «после» (7 пар, расхождений: 0)
   python figures/fix_dark_svg.py --all              # переклеивает tool_sha256/cache_key всех 24 манифестов (идемпотентно)
   Get-ChildItem figures -Directory | Where-Object { Test-Path "$_/manifest.json" } | ForEach-Object { python figures/build.py --lesson $_.Name --verify }   # 24 × OK
   ```
   После прогона в этот отчёт добавляется строка-доказательство (её проверяет
   `test_inv_5_vis23d_report_has_l06_proof`): `l06: пар до/после: 7/7; расхождений: 0` — **не добавлять, пока прогон
   не выполнен**. До переклея красные: VIS-23а, VIS-23г, `tests/test_ENV47.py` (ищет актуальные манифесты),
   `test_env28b_verify_ok_without_rerun`.
2. **`tests/test_ENV46.py::test_env94…` — противоречие в спеке (нужно решение архитектора/формана).** Критерий 8
   требует ENV-46 зелёный «без правок», Т.4 утверждает, что тест читает константы как атрибуты модуля. Фактически
   строки 163–166 разбирают исходник через `ast.literal_eval` над присваиваниями `DARK_*`:
   `ValueError: malformed node or string on line 42: <ast.Attribute …>` после перехода на `_palette.DARK_BG`.
   Реализация без литералов (критерий 4, VIS-2) этот тест не проходит никак. Предлагаемая правка — 2 строки,
   инвариант ENV-94 («DARK_BG/DARK_TEXT инструмента равны --bg/--text app.css») сохраняется: заменить
   `consts = {t.id: ast.literal_eval(n.value) …}` на `consts = {n: getattr(rg, n) for n in ('DARK_BG', 'DARK_TEXT') if hasattr(rg, n)}`
   (`rg = _tool()` уже загружен строкой выше); строка 166 без изменений. Файл вне разрешённых путей VIS-01 — не трогал.
3. **`.venv-tests` расходится с `tests/requirements-tests.txt`** на машине кодера: Python 3.13.3 (пин — 3.12), нет
   seaborn, numpy 2.3.5, pandas 3.1.2, matplotlib 3.11.2. Ничего не устанавливал; проверку seaborn делал системным
   Python 3.13.3 + seaborn 0.13.2 + matplotlib 3.10.7. В образе `course-tests` проверка обязательна.
4. **Песочница сессии:** `os.mkdir(mode=0o700)` (так pytest и `tempfile` создают каталоги) даёт нечитаемый каталог
   (`WinError 5`) — отсюда ERROR в headless-тестах ENV-18/40/51 и `PermissionError` при очистке `%TEMP%\…\env26-*`;
   сеть и Chrome недоступны (`URLError: timed out`, «браузер не поднялся»). Для запуска pytest локально
   применялся плагин `%LOCALAPPDATA%\Temp\vis01_pytest_sandbox_fix.py` (`Path.mkdir` с mode 0o777) +
   `-p no:cacheprovider --basetemp=…`; в репозиторий не входит. Два пустых каталога, созданных с 0o700,
   `.probe_m700/` и `.pytest_tmp_vis01/`, из песочницы не удаляются (`Permission denied`, git warning) —
   удалить вне песочницы: `Remove-Item -Recurse -Force .probe_m700, .pytest_tmp_vis01`.

## Замечания по спеке (не правки, а расхождения формулировок)

- **VIS-2, исключения.** В перечне исключений назван `"black"` только в `restyle._is_black`, но `"black"` есть и в
  `restyle._recolor_black_edges` (`black = _rgb("black")`, строка 131) — тело функции заморожено Т.4 («Тела функций
  не меняются»). В тесте исключены обе функции; если исключение должно быть только одно — нужно решение архитектора.
- **`plotly-theme.js` вне региона:** литералы только в `BLACKS`/`WHITES` (строки 72–73 базы) — закрытый список
  исключений VIS-2; `'rgba(0,0,0,0)'` вне региона не встречается (исключение оставлено в тесте как страховка).
- **`figures/style/light.mplstyle`** — файл-описатель: `figures/runner.py` его не читает (как и `dark.mplstyle`
  не читает), палитра фигур идёт через `restyle.py`. Это соответствует Т.3 («аналогичный формат») и шапке файла.
- **`extra.css`**: генератор меняет значение в строке `@token`, разрешая `figure-bg` по `themes.light`
  (светлая и тёмная темы для этого токена равны — иначе `TokenError`).
- **ADR D7 п. 1** сформулирован как требование («0 расхождений»), а не как свершившийся факт — до прогона л06.

## Для формана (не делал — вне границ кодера)

- `IMPROVEMENT-BACKLOG.md`/`docs/PROGRESS.md`: VIS-01 — «реализация готова, ждёт Р.1 (docker: прогон л06 →
  переклей 24 манифестов → `--verify` 24 × OK) и решения по `tests/test_ENV46.py::test_env94`»; после переклея —
  коммит `VIS-01: переклей манифестов (Р.1)` (24 × `figures/<slug>/manifest.json` + строка в отчёте).
- Утверждение ADR 0047 заказчиком (D2 — выбор типографики A/B) — до старта VIS-02.
