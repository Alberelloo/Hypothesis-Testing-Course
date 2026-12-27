# P1-02-4 — кодер C: волна 4 (M4-1 и фаза 4)

## M4-1 — `manifest.json` teacher-only вне `lectures/`

**Дата:** 2026-12-27. **База:** main `dd18ae26` (решения волны 4). **Коммит:** `P1-02-4a: M4-1 — manifest.json teacher-only вне lectures, оговорки в course_paths` (сообщение — по указанию lead; в брифе было `P1-02-4: M4-1 …`).
**Не push.**

### Что сделано

1. `site/course_paths.py::is_teacher_only_path`: правило `manifest.json` применяется только вне `lectures/`.
   В цикле по `low`: `if name == "manifest.json" and low[0] == "lectures": continue`.
   Узко: только `manifest.json`. `build-info.json`, `report.md`, каталоги `check`/`solution` и остальные
   запрещённые имена под `lectures/` остаются teacher-only (например, `lectures/x/truth.json` → `True`).
   Докстринг дополнен; регистр/разделитель путей — как раньше.
2. `site/build_versions.py::_check_personal` (проверка Student на teacher-only пути):
   удалены `t_lectures` и оговорка «путь под `lectures/`, существующий в Teacher, не утечка».
   Теперь просто `if course_paths.is_teacher_only_path(p): problem`.
3. `site/generate_and_publish.py::_verify_privacy` (ветка `privacy.teacher_only_leaks`):
   удалены `t_paths`/`t_lectures` и оговорка `lectures/**/figures/manifest.json`; остался
   общий `privacy.teacher_only_leaks(s_paths)` → problem. Другие места `_verify_privacy` не менялись.
4. `tests/test_P1_02_contracts.py::test_f1_i5_is_teacher_only_path` расширен:
   добавлены `solutions/p1-1/manifest.json`, `practices/p1/teacher/manifest.json`,
   `students/Иванов/data/manifest.json`, `lectures/x/truth.json` → `True`;
   `lectures/03. A-B/figures/manifest.json` → `False`. Остальные кейсы без изменений.
5. Тесты `test_P1_02_publish.py`/`test_P1_02_privacy.py` менять не понадобилось: ожиданий,
   утверждавших старую оговорку, в них не было; после изменения предиката они зелёные.

### Файлы M4-1

- `site/course_paths.py`
- `site/build_versions.py`
- `site/generate_and_publish.py`
- `tests/test_P1_02_contracts.py`
- `reports/coder-P1-02-4.md`

Запрещённые брифом файлы (`git_host.py`, `privacy.py`, `publish_versions.py`, `teacher_repo.py`,
`registry.py`, `course_config.py`, `students_list.py`, `site/version_export/**`, `practice-kit/**`,
`1. Дизайн и анализ экспериментов/**`, `.github/**`, `specs/**`, `docs/**`) не тронуты.
`tests/test_P1_02_publish.py`, `tests/test_P1_02_privacy.py` — тоже без правок (не потребовались).

### Проверки

- `.venv-tests\Scripts\python.exe -X utf8 -m pytest tests/test_P1_02_contracts.py -q` → **33 passed in 0.14s**.
- `.venv-tests\Scripts\python.exe -X utf8 -m pytest tests/test_P1_02_publish.py tests/test_P1_02_privacy.py -m "not slow" -q` → **118 passed in 163.13s**.
- `git grep -n -E "figures/manifest|lectures.*manifest" -- site tests`:
  - `site/` — пусто (оговорок нет; правило описано в докстринге `course_paths`);
  - остались два попадания: (а) новая проверка в `tests/test_P1_02_contracts.py:120` —
    намеренный литерал из брифа; (б) предсуществующий `tests/test_ENV34e_b.py:180` — это
    ожидание экспорта лекции в аудите ENV-163, не оговорка M4-1 и не в разрешённых к правке файлах.
- Проверка реального экспорта после M4-1 (мысленно/по коду): `lectures/**/figures/manifest.json`
  теперь `False` в самом `is_teacher_only_path`, поэтому `_check_personal`/`_verify_privacy`
  не считают их утечками без локальных исключений. Реальный `t3-export` не пересобирался.
- Известное ограничение: `is_teacher_only_path("lectures/x/truth.json")` → `True` (не ослаблено);
  пути с `manifest.json` вне lectures (в т.ч. `practices/p1/teacher/manifest.json`) → `True`.

### Отклонения / вопросы

- Сообщение коммита — `P1-02-4a: …` по указанию lead (в брифе §3 указан вариант `P1-02-4: …`).
- Пункт брифа «grep пусто (кроме докстринга)» буквально невыполним без правки
  `tests/test_ENV34e_b.py` (предсуществующее ожидание `figures/manifest.json` в аудите экспорта)
  и без литерала теста, который сам бриф требует добавить; оба не являются оговорками.
- Остальное — по фазу 4 будет дополнение этого отчёта.

---

## Фаза 4 — README студента, окна/дедлайны, попытки, `publish --component ticket|case|all`

**Дата:** 2026-12-27. **База:** `2a77a096` (M4-1). **Коммит:** `P1-02-4: README студента, окна и дедлайны, попытки, publish --component ticket|case|all (фаза 4)`. **Не push.**

### Файлы фазы 4

| Файл | Что |
|---|---|
| `site/windows.py` | **новый**: `ticket_window`, `case_deadline`, `check_practice`, `fmt_readme`, `fmt_csv`; только `zoneinfo`, без ручных смещений |
| `site/student_readme.py` | **новый**: `render(row, *, practice, tz, template_text=None)` по B.5; 5 ключей; заглушки §2.7; детерминизм, LF, UTF-8 без BOM, один `\n` |
| `site/voice_client.py` | **новый**: `Protocol VoiceClient` (`create_ticket_link`, `create_case_link` → `tuple[str,str] | None`), `NoVoiceClient` (ничего не создаёт, один раз печатает «voice не настроен — ссылки не создаются» за экземпляр) |
| `site/generate_and_publish.py` | `_generate_in_clone`: попытки (1..N, `--student`/`--attempt`, D11), папка только последней попытки, билет с retry, D7; `cmd_generate` принимает `--student`/`--attempt`; `_publish_plan`, `_apply_publish_change`, `_publish_dry_run`, `cmd_publish` для `ticket|case|all|materials`; единая точка `# --- 5A (кодер D): подменить реализацией голосового сервиса ---` + `NoVoiceClient`; сводка и сообщения по компоненту |
| `site/build_versions.py` | F4-I8 в `_check_personal`: попытки 1..N без пропусков, данные = решению последней попытки, README байт-в-байт из последней строки, README ⇔ опубликован билет/кейс; зеркало README-отличия печатается как «README отличается от реестра: <ФИО>»; импорт `student_readme`/`windows`/`course_config` |
| `site/variants.py` | `ticket_for(..., *, retry=0)`: при `retry > 0` HMAC-строка `ticket\|p1\|<ref>\|<attempt>\|<retry>`; при `retry=0` поведение побайтно прежнее |
| `site/teacher_setup/student_README_template.md` | 5 ключей: `{fio}`, `{ticket_url}`, `{ticket_window}`, `{case_url}`, `{deadline}`; строка окна — `- Окно: {ticket_window}`; комментарий шапки — 5 ключей и 4 заглушки §2.7 |
| `tests/test_P1_02_windows.py` | **новый**: F4-I3 (10:00→18:00, 15:59:59→23:59:59, 16:00:00→23:59:59, 18:00→23:59:59, 23:30→23:59:59, hours=1 при 23:30, hours=24 при 10:00), DST Europe/Berlin 2027-03-28 (+02:00, не хардкод), `check_practice` 3 исхода, `fmt_*`, 4 комбинации публикации, F4-I1/F4-I10, `NoVoiceClient` |
| `tests/test_P1_02_publish.py` | +10 быстрых тестов фазы 4: TC4-1/2/3/7 (валидация, коллизия билета, неудачная новая попытка)/4+8/5/9/10, F4-I8 прямой тест |
| `tests/test_P1_02_generate.py` | тест `test_status_stub_and_publish_requires_component` (старый тест заглушек обновлён: status 5A; publish без `--component` → rc 2 «укажите --component: ticket | case | all | materials») |
| `tests/test_P1_02_contracts.py` | F1-I7 — 5 ключей, новые заглушки §2.7, отсутствие window_start/window_end |
| `tests/test_P1_02_privacy.py` | `PrivacyWorld.publish(component)` и параметризация F6A-I2 по `materials|ticket|case|all` (гейт до плана: rc 2 без записи) |

### T4 → где

- **T4.1** — `site/student_readme.py::render`, `site/teacher_setup/student_README_template.md`; рендер целиком из последней строки (D2/D3), пустые ссылки — заглушки §2.7.
- **T4.2/T4.8** — `site/windows.py` (чистые функции, `zoneinfo`), `check_practice` в `_publish_plan` до generate; ошибки → rc 2.
- **T4.3** — `cmd_publish`: `ticket|case|all`; `case` не читает `статус_билета` (только копирует его как есть через реестр); `--student` — action append, по имени или `student_ref`; `--attempt N` — ровно строка (N≥2 требует `--student`, новая — только `max+1`).
- **T4.4** — `site/voice_client.py`; в `cmd_publish` один `NoVoiceClient()` за комментарием 5A, вызывается для строк области; `None` → ссылки не создаются, сводка «— (voice не настроен)».
- **T4.5** — `windows.fmt_readme` (`DD.MM.YYYY HH:MM`), `windows.fmt_csv` (ISO с секундами и offset `+03:00`); значения хранятся в реестре и README строится из них.
- **T4.6** — `variants.ticket_for(retry=...)`; `_generate_in_clone` / `cmd_generate`: область попыток, `--student`/`--attempt`, новые строки только `max+1`, неудачная новая попытка не оставляет строки (D7), установка папки только для последней попытки, `output` с «(попытка N)» только при N>1; retry билета при коллизии `k=2,3,…`.
- **T4.7** — `cmd_publish`: план до generate (`check_practice`, конфликт «записанное ≠ конфигу» → rc 2 без записи), `опубликовано_*` только впервые, `окно/дедлайн` из конфига только для пустых, README перерендер для строк области с ≥1 опубликованным компонентом / удаление лишнего README, коммиты Teacher/Student одним сообщением по компоненту, сводка «ФИО | вариант | билет | окно билета | дедлайн кейса | ссылки».
- **T4.8** — `windows.py` + `student_readme.py`, см. выше.

### Проверки

- `pytest tests/test_P1_02_windows.py tests/test_P1_02_publish.py tests/test_P1_02_generate.py tests/test_P1_02_contracts.py -m "not slow" -q` → **103 passed, 2 deselected in 343.83s**.
- `pytest tests/test_P1_02_privacy.py -m "not slow" -q` → **111 passed in 53.89s** (с параметризацией F6A-I2 по 4 компонентам).
- `tests/test_ENV34c_p1.py -k n6 (build_versions._check_outputs)` — прогон на M4-1 был зелёный; после фазы 4 `_check_outputs` не менялся (кроме `_check_personal`), см. полный прогон тестера.
- Реальные/медленные TC4-1/TC4-5, validate/export/build_site — по брифу тестер T4; в этом коммите не запускались.

### Решения и отклонения фазы 4

1. **Заглушка `case_url` — по спеке §2.7: «ссылка на защиту появится после публикации преподавателем»** (в брифе §4.2 при перечислении пропущено «на защиту»). В шаблоне/комментарии и `student_readme.PLACEHOLDER_CASE_URL` — этот текст; `ticket_url` — «ссылку выдаст преподаватель», `ticket_window` — «будет объявлен при выдаче билета», `deadline` — «дедлайн будет объявлен при публикации».
2. **Комментарий-инструкция шаблона не попадает в README.** `student_readme.render` удаляет ведущий HTML-комментарий до `str.format`: иначе он тоже форматировался бы и при публикации `case` менял «раздел 1»/документ, а в опубликованном README оставались бы слова-заглушки в комментарии. Сырой шаблон сохраняет 5 ключей, 4 заглушки и документацию; проверка F1-I7 читает сырой шаблон.
3. **`_check_personal` теперь читает `course_config.toml`** (раньше фаза 3 его не читала, вопреки пометке брифа): F4-I8 нужны `practice`/`timezone`. При отсутствии/ошибке конфига при наличии персонального слоя — problem. F4-проверки выполняются, только когда есть реестр, конфиг и список; CI-дерево без персонального слоя их не запускает.
4. **Версия сообщения о README в зеркале.** Для `students/<ФИО>/README.md` при несовпадении blob'ов Student/Teacher `_check_personal` печатает `README отличается от реестра: <ФИО>` (TC4-5 требует эту фразу при порче README в Student); для остальных файлов — прежнее «зеркало — sha256 blob…». Teacher-версия README-проверки (рендер из последней строки) отдельно даёт «README отличается от реестра: <ФИО>».
5. **`--attempt` по умолчанию `None`** (не 1) у `generate` и `publish`: отличает «все существующие попытки / последняя» от явного `--attempt N`. `--student` — `action="append"`; для `N≥2` без `--student` — rc 2 (T4.6/D6). `generate` без `--attempt` обрабатывает attempt1 и все существующие попытки каждого выбранного студента; `publish` без `--attempt` — последнюю попытку каждого студента.
6. **Применение компонента выполняется дважды идемпотентно**: первый проход — до `_check_personal(clone, None)` (D3/F4-I8), затем тот же `_apply_publish_change` передаётся в `push_with_retry` как mutate, чтобы после non-fast-forward свежий клон получил те же изменения. `NoVoiceClient` один на запуск, поэтому строка «voice не настроен…» печатается один раз. `git pull --ff-only` на грязном рабочем дереве при неизменном remote проходит (проверено тестами).
7. **`_check_personal` для неудачной новой попытки**: строка N≥2 удаляется из `rows` в `_generate_in_clone` по D7; attempt1 при сбое по-прежнему сохраняет строку «сбой: …» (F2/N6 без изменений).
8. **`--dry-run`**: для `materials` сохранён прежний вывод «будет скопировано / уже равно» (плюс фильтр `--student`); для `ticket|case|all` — таблица плана из кэша с действиями «зафиксировать окно», «зафиксировать дедлайн», «уже выдано»/«уже выдан», отказ конфликта — rc 2; без git/сети/записи.
9. **Известные ограничения:** `windows.case_deadline` складывает `issue_at + deadline_hours` как локальное стенное время через `zoneinfo` (для Europe/Berlin переход 2027-03-28 даёт 09:30+02:00); тикет-окно считается так же. `check_practice` печатает warning о `issue_at` в прошлом и для ticket-only запуска (функция не знает компонент); это не отказ. `--component` с неизвестным значением по-прежнему отсекается argparse (SystemExit), а не rc 2; отсутствие `--component` даёт rc 2 с подсказкой по брифу.
10. **Тесты privacy** параметризованы компонентом в F6A-I2 (как просил бриф); ожидания гейта не ослаблены. В `tests/test_P1_02_generate.py` обновлён только тест заглушек фазы 3, остальные тесты фазы 2 не менялись.

### Вопросы ревьюеру

- Подтвердить выбор текста `case_url` по §2.7 («…на защиту…») при расхождении с перечислением в §4.2 брифа.
- Подтвердить удаление ведущего HTML-комментария шаблона из рендера (иначе «раздел 2»/состав документа меняется при публикации компонента из-за `str.format` в комментарии).
