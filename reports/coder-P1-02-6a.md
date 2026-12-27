# P1-02-6a — отчёт кодера D (DeepSeek Flash)

**Дата:** 2026-12-27 · **Ветка:** `main` локально, без push.
**База:** HEAD `bbc1cc4906bb916940e93d46fd8c6b59fe242a43` (main).
**Коммит:** `P1-02-6a: git_host.py (видимость GitHub) и privacy.py — проверки приватности как библиотека (фаза 6A-модуль)`.

## Файлы коммита (только мои)

- `site/git_host.py` — новый (T6A.1, T6A.4; F6A-I6).
- `site/privacy.py` — новый (T6A.2, T6A.5; F6A-I1, I2, I3, I5).
- `tests/test_P1_02_privacy.py` — новый (TC6A-1, 2, 3, 6, 5; N7, N12, N14).
- `reports/coder-P1-02-6a.md` — этот отчёт.

Не трогал: `site/generate_and_publish.py`, файлы кодера C (`students_list.py`, `course_config.py`,
`variants.py`, `registry.py`, `teacher_repo.py`, `tests/test_P1_02_generate.py`,
`reports/coder-P1-02-2.md`), `site/build_versions.py`, `site/publish_versions.py`,
`site/build_site.py`, `.github/workflows/**`, `practice-kit/**`,
`1. Дизайн и анализ экспериментов/**`, П2–П7, `site/teacher_setup/*`, `specs/**`, `docs/**`,
`.gitignore`, другие тесты. Зависимостей не добавлял: только stdlib (`json`, `os`, `re`,
`urllib`, `http.client`, `dataclasses`, `pathlib`, `sys`, `typing`). `site/course_paths.py`
импортируется без изменений.

## Что сделано

### T6A.1 — `site/git_host.py`

Публичный API: `Host` (dataclass), `HostError(code, message)`, `detect(url)`,
`visibility(url, *, token=None, transport=None, timeout=10)`, `token_from_env(kind, env=None)`,
`redact(text, *tokens)`.

- `detect(url) -> Host(kind, host, owner, repo, api_base)`, `kind ∈ {"github", "gitlab", "local"}`:
  - `https://github.com/<owner>/<repo>[.git]` (в т. ч. с `/`, query/fragment отбрасываются),
    `git@github.com:<owner>/<repo>[.git]`, `ssh://git@github.com/...`, `git://github.com/...`
    → `kind="github"`, `host="github.com"`, `api_base="https://api.github.com"`;
  - аналоги `gitlab.com` (https, scp/ssh) → `kind="gitlab"`, `host="gitlab.com"`,
    `api_base="https://gitlab.com/api/v4"`; подгруппы GitLab поддерживаются:
    owner — путь группы (`group/subgroup`), repo — последний сегмент;
  - локальный путь (абсолютный/относительный, Windows `C:\...`, UNC) и `file://`
    → `kind="local"`, `host=owner=repo=api_base=None`;
  - неизвестный хост и GitHub Enterprise (не `github.com`) → `HostError("unsupported_host",
    "хост не поддерживается: <host>")`; пустой адрес или URL без owner/repo →
    `HostError("invalid_url", "не удалось разобрать URL репозитория")`.
- `visibility`:
  - GitHub: `GET https://api.github.com/repos/{owner}/{repo}` (owner/repo URL-экранируются);
    заголовки `Authorization: Bearer <token>` (только если токен задан), `Accept:
    application/vnd.github+json`, `X-GitHub-Api-Version: 2022-11-28`, `User-Agent`;
    ответ 200 → JSON-поле `visibility` (`public` | `private` | `internal`);
  - `transport` — инъекция `(method, url, headers, timeout) -> (status, body)`; по умолчанию
    `urllib.request` (HTTPError превращается в `(status, body)`, токен в URL не попадает
    никогда — только заголовок). `timeout` по умолчанию 10, передаётся транспорту;
  - GitLab → `NotImplementedError("GitLab-адаптер — фаза 6B (В-12)")` (транспорт не зовётся);
  - локальный путь → `None` (транспорт не зовётся);
  - ошибки — `HostError` с одной строкой (T6A.4), все сообщения прогнаны через `redact`:

    | Ситуация | `code` | Точный текст |
    |---|---|---|
    | 401 | `unauthorized` | `токен не задан или истёк: задайте COURSE_GITHUB_TOKEN` |
    | 403 | `forbidden` | `нет прав на запись в <owner>/<repo>` |
    | 404 | `not_found` | `репозиторий не найден или нет доступа` |
    | сеть/таймаут | `network` | `нет связи с <host>` |
    | невалидный JSON / нет поля `visibility` / иной статус | `bad_response` | `неизвестный ответ <host>` |
    | неизвестный хост / GitHub Enterprise | `unsupported_host` | `хост не поддерживается: <host>` |
    | пустой/неразбираемый URL | `invalid_url` | `не удалось разобрать URL репозитория` |

    Сеть: `OSError` (URLError, ConnectionError, TimeoutError, socket.timeout, SSLError) и
    `http.client.HTTPException` → `HostError("network", "нет связи с <host>")`.
- `token_from_env(kind, env=None)`: github → `COURSE_GITHUB_TOKEN`, gitlab →
  `COURSE_GITLAB_TOKEN`, иначе `None`; отсутствующая/пустая/пробельная переменная → `None`
  (значение обрезается по краям).
- `redact(text, *tokens)`: каждое вхождение каждого непустого токена → `***`; длинные токены
  заменяются раньше коротких (иначе хвост токена остался бы виден); `None`/`""` игнорируются.

### T6A.2 / T6A.5 — `site/privacy.py` (чистые функции, без сети)

Импорт соседа: `sys.path.insert(0, <каталог site>)` → `from course_paths import
STUDENT_TEACHER, is_teacher_only_path, student_ref` (после импорта добавленный путь убирается,
чтобы не засорять `sys.path`).

- `Decision(allowed, reason=None, warning=None)` (dataclass, порядок полей как в брифе),
  `PrivacyReport(problems=[], warnings=[])`.
- `check_repositories(teacher_visibility, student_visibility, *, allow_public_student_repo,
  command, student_count)`:
  - Teacher `!= "private"` (в т. ч. `None` и `internal`) → отказ **для любой команды**, текст
    `репозиторий преподавателя должен быть приватным (сейчас: <public|internal|не определена>)`;
  - Student `private` → разрешено, без предупреждения;
  - Student `public`/`internal` + флаг `False`: `publish` → отказ
    `репозиторий студентов публичный; сделайте его приватным или установите allow_public_student_repo = true на тестовый период`;
    `setup`/`generate`/`status`/`verify` → `allowed=True`, `reason=None`, `warning=None`;
  - Student `public`/`internal` + флаг `True` → `allowed=True` с предупреждением
    `публично станут: ФИО (<N> человек), ссылки-токены, данные вариантов` (`N = student_count`)
    для любой команды;
  - Student `None` (или нераспознанное значение) → как `public` с флагом `False`: `publish` →
    отказ `видимость репозитория студентов не определена`; остальные команды → разрешено.
- `scan_student_tree(student_root, names) -> list[str]`:
  - рекурсивно обходит дерево (`.git` пропускается); путь в находках — относительно корня,
    через `/`, описание: `<путь>: ФИО «<имя>» в пути` / `… в содержимом`;
  - ищет отображаемые имена и `student_ref` в компонентах пути и в содержимом текстовых
    файлов; сравнение регистронезависимое, с `ё→е` и схлопыванием любых пробельных серий
    (включая переводы строк) → один пробел; дубли имён по свёрнутой форме схлопываются;
  - исключение адресное по имени: вхождение имени X не считается находкой только внутри
    `students/<папка X>/…` (папка сравнивается с X по `student_ref`). Имя другого студента
    в чужой папке — находка; имя X в корне/лекциях/чужой папке — находка;
  - бинарные пропускаются по содержимому: NUL-байт **или** известное бинарное расширение
    (`.png`, `.jpg`, `.pdf`, `.zip`, `.bin`, `.dat`, `.exe`, `.woff`, `.mp3`, `.sqlite`,
    `.npy`, `.xlsx` и т. п.; путь бинарного файла всё равно проверяется);
  - нечитаемые файлы (OSError) пропускаются; `names=[]`/нет каталога → `[]`.
- `scan_source(tracked, names, tokens) -> list[str]` для `git ls-files` (пары путь + содержимое
  или `None`): путь с компонентом `.course-tools` → `<путь>: служебный путь .course-tools/`;
  ФИО (та же свёртка, что выше) в пути/содержимом → `<путь>: ФИО «…» в пути|в содержимом`;
  токен (точная подстрока) в пути/содержимом → `<путь>: токен в пути|в содержимом`.
  `content=None` / `bytes` (декодируется с `errors="ignore"`) / `str`; пустые токены и имена
  игнорируются.
- `verify_privacy(teacher_visibility, student_visibility, *, allow_public_student_repo,
  student_root, student_names, student_refs) -> PrivacyReport`: `check_repositories(...,
  command="verify", student_count=len(student_names))` + `scan_student_tree(student_root,
  [*student_names, *student_refs])`; отказ → в `problems`, предупреждение о публичном
  Student + флаге → в `warnings`. Если отказ по Teacher уже случился, но Student
  `public`/`internal` и флаг `True`, предупреждение всё равно попадает в `warnings`.
- `teacher_only_leaks(paths)`: `[p for p in paths if is_teacher_only_path(p)]`
  (порядок сохраняется; учебный `students/…/data/assignments.csv` не флагуется).

## Тесты

`tests/test_P1_02_privacy.py` — 97 тестов, без сети (только `FakeGitHost`-транспорт):

```
.venv-tests\Scripts\python.exe -m pytest tests/test_P1_02_privacy.py -q -p no:cacheprovider
97 passed in 0.27s
.venv-tests\Scripts\python.exe -m pytest tests/test_P1_02_privacy.py tests/test_P1_02_contracts.py -q -p no:cacheprovider
130 passed in 0.48s
.venv-tests\Scripts\python.exe -m compileall -q site/git_host.py site/privacy.py tests/test_P1_02_privacy.py
(rc 0)
```

Покрытие инвариантов/TC:

| Инвариант / TC | Тесты |
|---|---|
| F6A-I1 / TC6A-1 | `test_tc6a_1_teacher_not_private_refused_for_every_command` (3 видимости × 5 команд), `test_tc6a_1_teacher_public_refused_even_when_student_public_allowed` |
| F6A-I2 / TC6A-2 | `test_tc6a_2_student_public_without_flag_blocks_only_publish`, `test_tc6a_2_internal_is_public`, `test_student_visibility_none_publish_refused` |
| F6A-I3 / TC6A-3 | `test_tc6a_3_public_student_with_flag_warns` (2 видимости × 5 команд, «(70 человек)», «ссылки»), `test_teacher_private_student_private_no_warnings` |
| F6A-I5 / TC6A-5 | `test_f6a_i5_scan_source_finds_three_leaks`, `test_f6a_i5_scan_source_clean_is_empty`, `test_scan_source_finds_name_and_token_in_paths` |
| F6A-I6 / TC6A-6 / N12 / N7 | `test_tc6a_6_http_error_messages` (401/403/404 дословно), `test_tc6a_6_network_error_message` (ConnectionError/TimeoutError/URLError/IncompleteRead), `test_tc6a_6_bad_response_message`, `test_redact_*`, `test_visibility_github_reads_visibility_field` (токен только в заголовке, не в URL), `test_visibility_without_token_sends_no_authorization_header` |
| T6A.1 `detect` | `test_detect_github_variants` (6 URL), `test_detect_gitlab_variants` (5), `test_detect_local_variants` (8), `test_detect_unsupported_host` (4: GHE/bitbucket/gitlab.example.com), `test_detect_invalid_url` |
| T6A.1 GitLab/local | `test_visibility_gitlab_not_implemented` («фаза 6B», 0 вызовов транспорта), `test_visibility_local_returns_none_without_request` |
| T6A.5 / N14 | `test_scan_student_tree_brief_case`, `test_scan_student_tree_finds_name_in_path_component`, `test_scan_student_tree_other_students_name_in_own_folder_is_leak`, `test_scan_student_tree_case_yo_and_whitespace_insensitive`, `test_scan_student_tree_empty_names_and_missing_root`, `test_verify_privacy_*` (4), `test_teacher_only_leaks_is_wrapper_over_course_paths` |

Замечания по тестам:

- Для бинарного файла проверены оба признака: NUL-байт (`lectures/image.bin`) и известное
  расширение (`lectures/picture.png`) — в обоих случаях находок нет.
- `F6A-I4` (дубликаты ФИО по `student_ref`/`student_slug`, T6A.3) — вне 6A-модуля: по
  уточнению 2026-12-27 реализуется в `site/students_list.py` (фаза 2, кодер C) и тестируется
  в `tests/test_P1_02_generate.py` (N4). Здесь не дублируется.
- Сети нет: `visibility` в тестах вызывается только с `FakeGitHost`-транспортом; GitLab и
  local завершаются до вызова транспорта.

## Отклонения от спеки/брифа и принятые трактовки

Семантических отклонений от брифа §3 нет. Ниже — места, где текст оставлял выбор, и что
выбрано (для R2/волны 4):

1. **`verify_privacy`: «композиция двух предыдущих + scan_student_tree».** В сигнатуре брифа
   нет входа `tracked`, поэтому `verify_privacy` = `check_repositories(command="verify")` +
   `scan_student_tree`; `scan_source` остаётся отдельной функцией (её вход — `git ls-files`
   Source, а не Student-дерево) и будет вызван в волне 4 из `verify --privacy`/CLI.
   `teacher_only_leaks` тоже не вызывается внутри `verify_privacy` (в брифе — отдельная
   обёртка «то, что verify покажет в волне 4»); композицию с ней делает волна 4.
2. **Teacher `None` в тексте отказа.** Бриф: «(сейчас: <vis>)». Для `None` подставлено
   «не определена» (человекочитаемо); для `public`/`internal` — само значение. Условие
   отказа — `teacher_visibility != "private"` (как в спеке).
3. **Предупреждение о публичном Student.** Выдаётся при `student_visibility in
   ("public", "internal")` и `allow_public_student_repo=True` — для любой команды (не только
   `publish`). При `private` и флаге `True` предупреждения нет (публично ничего не станет).
   `verify_privacy` добавляет такое же предупреждение, даже если отказ по Teacher уже
   сформирован (проверка Teacher идёт первой и возвращает только причину).
4. **Студент с `None`/неизвестным значением.** `None` и любое значение вне
   `{private, public, internal}` — «видимость не определена»; `publish` — отказ, остальные
   команды — `allowed=True` без предупреждения (как «public с флагом False» из брифа).
5. **Прочие HTTP-статусы GitHub** (не 200/401/403/404) отображаются в `bad_response` с
   текстом `неизвестный ответ <host>` (тела ответа в сообщение не попадают).
6. **`http.client.HTTPException`** (оборванный ответ) дополнительно отнесён к `network`
   («нет связи с <host>»), кроме перечисленных в брифе `URLError`/timeout/`ConnectionError`.
7. **`Host.host` для local** — `None` (бриф не фиксирует значение; зафиксированы
   `kind="local"`, owner/repo `None`). `api_base` для local тоже `None`.
8. **Формат находок сканеров** бриф задаёт как «`<путь>: <что>`» без дословных строк;
   приняты: `…: ФИО «<имя>» в пути|в содержимом`, `…: служебный путь .course-tools/`,
   `…: токен в пути|в содержимом`. Путь — POSIX-относительный.
9. **Исключение `students/<ФИО>/…` — адресное по имени**: своя папка освобождает только
   вхождение своего имени; имя другого студента в ней — находка. Папка сравнивается по
   `student_ref` (поэтому `student_ref`-токен тоже освобождается). Это чуть строже, чем
   «не сканировать весь `students/`», и не противоречит T6A.5/P-Inv 3.
10. **Поиск имён** — регистронезависимый (casefold), `ё→е`, пробельные серии → один пробел;
    поэтому `«Иванов Иван»` находится и в `«ИВАНОВ\nИВАН»`, и в `«иванов иван»`. Токены —
    точная подстрока (регистрозависимо). Это шире, чем точное вхождение, но не даёт ложных
    пропусков.
11. **Бинарные файлы в `scan_student_tree`**: кроме NUL-байта учитывается известное
    бинарное расширение (список в `_BINARY_SUFFIXES`); `.ipynb`, `.md`, `.csv`, `.json`,
    `.py`, `.toml`, `.yml`, `.html`, `.css`, `.js`, `.svg` и файлы без расширения — текст.
    Текстовые файлы декодируются UTF-8 с `errors="ignore"` (как в брифе).
12. **`token_from_env`** обрезает пробелы по краям и пустую строку считает отсутствием токена.
13. **Расхождение формулировок спеки.** §2.10 (строка «`internal`/`public` без флага →
    отказ») читается широко, но §3 T6A.2/F6A-I2 и бриф §3.3 явно: без флага запрещён только
    `publish`, а `setup`/`generate`/`status`/`verify` разрешены (пишут только в Teacher).
    Реализовано по T6A.2/F6A-I2 и брифу. В `verify_privacy` (команда `verify`) такой
    публичный Student без флага поэтому проблемой не считается — см. вопрос ниже.
14. **`detect`** дополнительно принимает `http://`, `ssh://`, `git://`, `git+ssh://` для
    известных хостов и подгруппы GitLab; лишние `invalid_url`-ошибки — только для пустого
    адреса/URL без owner/repo. На обязательные варианты из брифа это не влияет.
15. **`Decision`/`PrivacyReport`/`Host`/`HostError`** — обычные (не frozen) dataclass/Exception;
    `HostError.message` и `str(exc)` — текст, `HostError.code` — код из таблицы выше.

## Что остаётся волне 4

- Встраивание в CLI (не делал, `site/generate_and_publish.py` не трогал):
  - перед `setup`/`generate`/`publish` (и при необходимости `status`) получить видимости
    `git_host.visibility(...)` с `token_from_env` и передать в `privacy.check_repositories`
    с `command` и `student_count`; при `allowed=False` — напечатать `reason` и выйти до любых
    записей/вызовов voice (F6A-I1/I2, 0 коммитов);
  - при `warning` — печатать предупреждение в консоль;
  - ловить `HostError` и печатать `str(exc)` одной строкой без traceback (T6A.4).
  - `visibility` для local возвращает `None`: волна 4 решает, как трактовать неподтверждённую
    видимость (бриф: «решает вызывающий — волна 4»).
- `verify --privacy`: собрать `student_root`/имена, вызвать `verify_privacy`, печатать
  `problems`/`warnings`; отдельно — `teacher_only_leaks(paths)` по дереву Student и
  `scan_source(tracked, ...)` по `git ls-files` Source (F6A-I5, P-Inv 3, 13).
- F6A-I4 (дубликаты ФИО) — фаза 2, `students_list.py` (кодер C).
- GitLab-адаптер `visibility` — фаза 6B (`NotImplementedError` уже стоит).
- Живые проверки GitHub API/реальной приватности — после встраивания (сети в этих тестах нет).

## Факты

- `git rev-parse HEAD` на старте и до коммита: `bbc1cc4906bb916940e93d46fd8c6b59fe242a43`.
- SHA-256 после финальных правок (до коммита):
  - `site/git_host.py` — `43b784a410f25cafbc443f26fe8bfdc415cbf6f4b66ea762e07631b3954141b2`
  - `site/privacy.py` — `ea094b3f53979676886860319883ac2edeb8f7aaa13406522710e25a24705946`
  - `tests/test_P1_02_privacy.py` — `aab0dc43d0b7a861ad7a7f3cce4322ec21fe3b157a332361281dfef6be752b96`
- Тайминги тестов (Windows, `.venv-tests`, Python 3.13.3, pytest 9.2.0):
  `test_P1_02_privacy.py` — 97 passed in 0.27s; вместе с `test_P1_02_contracts.py` — 130 passed
  in 0.48s; `compileall` — rc 0.
- До коммита `git status --short` показывал только мои новые файлы + чужие файлы кодера C
  (`site/students_list.py`), их не добавлял и не коммитил.
- Push не делал. История не переписывалась.

## Вопросы / на заметку R2

1. `verify_privacy` при публичном Student и `allow_public_student_repo=False` (команда `verify`)
   по контракту брифа проблем не возвращает, хотя `publish` будет отклонён. Если в волне 4
   `verify --privacy` должен показывать это как проблему готовности к публикации, нужна
   отдельная строка в CLI/`verify_privacy` (сейчас — только отказ на `publish`). Не менял
   контракт без решения.
2. Подтвердить, что `Host.host is None` для local и текст «сейчас: не определена» для
   Teacher `None` устраивают волну 4/ревьюера (бриф значения не фиксировал).
3. `scan_student_tree` сканирует `.ipynb`/`.md`/`.csv` и прочий текст как UTF-8; известные
   бинарные расширения пропускаются. Если в Student появятся крупные бинарные файлы без
   известного расширения и без NUL — их содержимое будет декодировано с `errors="ignore"`
   (ложных находок от самого декодирования нет, только случайные совпадения байтов).
