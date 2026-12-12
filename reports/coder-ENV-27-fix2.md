# ENV-27-fix2 (кодер): разбор @media с max-height — починены 9 красных в `test_ENV27`

**Задача.** Бриф ведущего (спеки нет): после ENV-41 краснеют 9 тестов `tests/test_ENV27.py` — «новое условие
@media, разбор не проверен». **База на старте:** HEAD `e845484` (ветка `autonomous-merged`). За время работы
в ветку пришёл чужой коммит `d5e373b` (ENV-47: `figures/**`, `tests/test_ENV21.py`, `tests/test_ENV47.py`,
`reports/coder-ENV-47.md` — файлы этого набора не затронуты); коммит задачи `215617d` лёг поверх него.
Уточнение отчёта (фактическая база и контрольный прогон после коммита) — следующим коммитом, только этот файл.

Файлы правки: `tests/test_ENV27.py`, этот отчёт. Не тронуты: `env/css/app.css` (условие
`@media (max-height: 53rem)` оставлено как есть), ноутбуки, `figures/**`, `site/build_site.py`, `ai-track/`.

## 1. Причина

`git log -S"(max-height: 53rem)" -- env/css/app.css` относит появление условия к коммиту `a75acf0` (ENV-41
«оглавление главной шире…»; комментарий CSS: «ENV-41: невысокое окно (≤ 53rem = 848 px)»). В брифе сказано
«ENV-41b» — уточнение: ENV-41b лишь ссылается на ступень в комментариях (`app.css`, строки 618, 645–648),
само правило внёс ENV-41.

Тест ENV-27 требует, чтобы каждое `@media`-условие `app.css` было известно разбору (`KNOWN_MEDIA`), иначе
`_media_applies` бросает AssertionError. Условия в белом множестве не было → краснели 9 тестов:
`test_env105_all_figure_images_share_column_width_and_keep_aspect`, `test_env105_detector_is_red_on_old_css`,
`test_env105_uneven_width_is_red` и 6 параметров `test_env105_mutations_are_red`.
Теста `test_env105_known_media_conditions`, на который ссылался docstring `_media_applies`, в файле не было.

## 2. Что изменено (`tests/test_ENV27.py`)

| Место | Было | Стало |
|---|---|---|
| `KNOWN_MEDIA` | 3 условия | + `(max-height: 53rem)` — 4 условия |
| `_media_applies` | `(media, scheme_dark, narrow)` | + необязательный `window_height=1080`; `max-height` истинно, пока высота окна ≤ порога. Порог считается из условия: `_limit_px` = N × `REM_PX` (16) — тот же коэффициент, что даёт `60rem = 960 px` для `max-width` |
| `max-width: 60rem` | флаг `narrow` | не менялся: флаг `narrow` (ширина окна ≤ 960 px) |
| `computed` | `(css, kind, state, narrow)` | + `window_height` (по умолчанию 1080 — ступень не действует, результат прежний) |
| `figure_problems` | каскад в широком/узком окне | то же на двух высотах окна: 700 и 1080 px (`WINDOW_HEIGHTS`); ширина вида фигуры — множество значений по всем окнам |
| проверка белого множества | `_media_conditions(css) <= KNOWN_MEDIA` | `media_problems(css) == []` — в обе стороны |
| новые тесты | — | `test_env105_known_media_conditions`, `test_env105_unknown_media_condition_is_red` ×2, мутация «ступень задела фигуру» |

## 3. Почему это усиление, а не подгонка

1. **Прежняя проверка ловила только неизвестное условие.** Условие, просто записанное в `KNOWN_MEDIA`, но не
   переключающееся в разборе (всегда истинное — ступень «действует» и на высоком экране), не ловилось ничем.
   Теперь для каждого условия из `app.css` — 2 схемы × 2 ширины × 2 высоты = 16 сверок с эталоном
   `_spec_truth` (спецификация CSS Media Queries; число 848 в эталоне — не результат разбора).
2. **Белое множество проверяется на равенство:** лишняя запись об условии, которого в `app.css` больше нет,
   — красный (прежнее `<=` такое пропускало).
3. **Каскад проверяется и в невысоком окне.** Правило уплотнения оглавления, задевшее фигуру, видно только
   при 700 px — на 1080 px ступень не действует, прежний одновысотный разбор был бы слеп.
4. **Пороги не набраны руками:** `53 × REM_PX = 848`, `60 × REM_PX = 960` — сверяются в тесте; граница
   включительная: 848 px — ещё невысокое окно, 849 px — уже высокое.
5. **Ничего не ослаблено:** все прежние 12 тестов (среди них 6 мутаций) на месте; единственная изменённая
   строка проверки — множество условий, на строго более сильную; `app.css` не менялся; инварианты
   ENV-105/ENV-106 не тронуты.

### Детекторы (прогоны на копиях файла — `reports-local/env27fix2-mutcheck.py`, основной файл не менялся)

| Мутант | Должен быть | Факт |
|---|---|---|
| CSS: `@media (min-height: 10rem)` вместо `(max-height: 53rem)` | красный | ловит `test_env105_unknown_media_condition_is_red`: `media_problems` даёт «новое условие @media, разбор не проверен: '(min-height: 10rem)'», `figure_problems` падает с той же диагностикой |
| CSS: `@media (max-height: 54rem)` — та же форма, другой порог | красный | то же: «форма знакомая» ≠ «порог сверен» |
| Код: условие в `KNOWN_MEDIA`, ветка `max-height` в `_media_applies` отключена | красный | `test_env105_known_media_conditions`: 1 failed — `('(max-height: 53rem)', False, False, 1080, False)`, `assert True is False` |
| Код: условие не внесено в `KNOWN_MEDIA` (исходное состояние) | красный | 11 failed / 5 passed: прежние 9 + `known_media` + мутация ступени |
| CSS: в блок `(max-height: 53rem)` добавлено `figure.figure img { height: 240px; }` | красный | мутация `test_env105_mutations_are_red` — needle `height: '240px'`. На копии файла с одной высотой окна (только 1080 px, как до правки) детектор её не видит — тест мутации красный (1 failed), на двух высотах ловит (2 passed): перебор высот необходим |

## 4. pytest

| Прогон | Результат | Лог |
|---|---|---|
| Docker `course-tests:latest` (`b42878a2ac65`): `docker run --rm -v "<репозиторий>:/work" -w /work course-tests:latest python -m pytest tests/test_ENV27.py tests/test_ENV45.py tests/test_ENV01.py -q -m "not slow" -p no:cacheprovider` | **45 passed, 3 skipped in 156.23s**, rc 0 | `reports-local/env27fix2-pytest-docker.log` |
| Docker, тот же образ и команда, **на закоммиченном HEAD `215617d`** (контроль после коммита); затем `tests/test_ENV01.py -q -k ENV01E` | **45 passed, 3 skipped in 83.47s**, rc 0; ENV01E — **2 passed, 23 deselected** | `reports-local/env27fix2-pytest-docker-head.log` |
| хост `.venv-tests`, `pytest tests/test_ENV27.py -q -m "not slow" -k "not bundle"` | 15 passed, 1 deselected | вывод в сессии |
| хост `.venv-tests`, `pytest tests/test_ENV45.py -q -m "not slow" -rs` (причина skip) | 7 passed | вывод в сессии |
| `python site/build_site.py` (хост, Python 3.13.3) | **rc 0**: `lessons: 24`, `playbook pages: 5`, `bank pages: 9`, `env: lessons 24, slides 494` | `reports-local/env27fix2-build.log` |

Раскладка Docker-прогона (по файлам): `test_ENV01.py` — 25 passed; `test_ENV27.py` — 16 passed;
`test_ENV45.py` — 4 passed, 3 skipped (браузерные: в образе нет Chrome; на хосте те же 7 проходят).

- **9 прежних падений исчезли.** Оставшихся падений нет.
- 2 падения `test_ENV01` из отчёта ENV-45 (`fatal: not a git repository` в связанном worktree) не
  воспроизвелись: прогон шёл в основном checkout, а не в worktree.
- Файлы коммита покрыты строками белого списка `tests/test_ENV01.py` (`^tests/test_ENV27\.py$`,
  `^reports/.*ENV-27.*\.md$`): проверено разбором `ALLOWED_RX` до коммита и прогоном `test_ENV01.py -k ENV01E`
  после коммита на `215617d` — 2 passed.

## 5. Честно: оговорки

1. **`REM_PX = 16` — базовый кегль браузера.** В `app.css` ни `html`, ни `:root` не задают `font-size`
   (правило `html, body {…}`, строка 120, задаёт только семейство); комментарии самого CSS исходят из
   16 px/rem (14.5rem = 232 px, 0.75rem = 12 px, 53rem = 848 px). Если базовый кегль когда-нибудь зададут иначе,
   тест сам этого не заметит — нужно править `REM_PX`; числа 848 / 960 зафиксированы в тесте намеренно.
2. `prefers-reduced-motion: reduce` по-прежнему «считается действующим» — не менял.
3. `max-width` остался флагом `narrow` (число ширины окна в разбор не передаётся) — как было; его порог 960 px
   зафиксирован тестом через `_limit_px`.
4. Проверка на равенство — сознательная жёсткость: удалить условие из `app.css` теперь можно только вместе
   с записью в `KNOWN_MEDIA`, иначе тест красный.
5. В рабочем дереве во время работы лежали чужие незакоммиченные файлы (`figures/**`, `tests/test_ENV21.py`,
   `tests/test_ENV47.py`, `reports/coder-ENV-47.md`); они вошли в ветку коммитом `d5e373b` (ENV-47),
   в коммит этой задачи не входят.
