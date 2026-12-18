# Кодер VIS-04: скилл `visual-design` и подключение к ролям

## Что сделано

- `.dsh/skills/visual-design/SKILL.md` (новый, 122 строки): frontmatter `name: visual-design`,
  `description` с «VIS» и «фигур»; 6 дословных H2-разделов спеки; принципы (одна идея,
  заголовок-вывод, подписи осей, печать допущения, обе темы, кегль 13 px при колонке 900 px,
  контраст 4,5:1, `color(role)`, `legend_outside`, «только рисует / не считает»);
  каталог 12 мотивов → 8 архетипов с обязательными подписями; паттерн графической ячейки;
  чек-лист машинными проверками (VIS-6/9/10/16/18/19/20, тесты и `figures/build.py`);
  «чего не делать». Hex-литералов нет.
- `dsh/plugins/course-pipeline/assets/architect.md`, `coder.md`, `reviewer.md`: после п. 2
  добавлен пункт 3 «Для задач `VIS-*` и любой правки графической ячейки загрузи и выполни
  скилл `.dsh/skills/visual-design/SKILL.md`» (последующие пункты перенумерованы; `tester.md`
  не менялся).
- `dsh/plugins/course-pipeline/assets/skill.md`: в «Доменные навыки» добавлен `visual-design`.
- `CLAUDE.md`: §4 (строка `.dsh/skills/` + «визуальный дизайн фигур»), §9 (строка таблицы
  `.dsh/skills/visual-design/` и абзац про архитектора/кодера/ревьюера для задач VIS и
  графических ячеек). Других правок нет.
- `dsh/README.md` и `dsh/plugins/course-pipeline/README.md`: `visual-design` в перечнях навыков.
- `tests/test_VIS04.py` (новый): VIS-12/13/14, VIS-60…VIS-63 + детекторы мутантов
  (frontmatter/description/course_viz, ассеты ролей, §4/§9/README, токены и hex, каталог,
  API/пути/ID, списки путей, синтетическая git-история, заморозка закрывающим коммитом,
  унаследованные пути, 10 строк `ALLOWED_RX`).
- `tests/test_ENV01.py`: `ALLOWED_RX` — блок VIS-04 из 10 строк (строка `^specs/VIS-04\.md$`
  уже была добавлена коммитом спеки; добавлены остальные 9 и комментарий).
- `tests/README.md`: строка про `tests/test_VIS04.py`.

Границы соблюдены: ноутбуки, `figures/**`, `course_viz/**`, `TOOL_FILES`, `design/**`, `env/**`,
`site/**`, ADR, тесты-стражи, бэклог/PROGRESS не тронуты; перевыгонки нет.

## Инварианты и тесты

| Инвариант | Тест(ы) |
|---|---|
| VIS-12 | `test_inv_vis12_skill_structure`, `test_inv_vis12_detector_mutants` |
| VIS-13 | `test_inv_vis13_roles_connected_to_skill`, `test_inv_vis13_detector_mutants` |
| VIS-14 | `test_inv_vis14_docs_list_visual_design`, `test_inv_vis14_detector_mutants` |
| VIS-60 | `test_inv_vis60_sections_and_tokens`, `test_inv_vis60_detector_mutants` |
| VIS-61 | `test_inv_vis61_catalog_12_motives_to_8_archetypes`, `test_inv_vis61_detector_mutants` |
| VIS-62 | `test_inv_vis62_api_paths_ids`, `test_inv_vis62_detector_mutants` |
| VIS-63 | `test_inv_vis63_boundary_*` (5 тестов), `test_inv_vis63_env01_allowed_rx_*` (2 теста) |

## Детекторы (ручная проверка до Docker)

Все не-git тестовые функции и синтетические git-детекторы вызваны напрямую в `.venv-tests`
(`python -` без pytest): 18/18 OK. Проверено, что мутанты ловятся: убрана строка/токен/
архетип/путь/ID, добавлен hex-литерал, удалён пункт ассета, удалена строка §9, подменены
VIS/«графическ» в абзаце, убрана строка `ALLOWED_RX`.

## Прогоны

### Docker (до коммита, артефакт untracked)

Команда:
`docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS04.py tests/test_ENV01.py tests/test_Q05.py tests/test_B13h.py -q -m "not slow" -p no:cacheprovider -rfEs`

Итог: `1 failed, 97 passed, 2 deselected in 752.13s (0:12:32)`; упал только
`test_B13h.py::test_inv_6_changed_paths_within_allowed_set` на untracked-путях
`.dsh/skills/visual-design/` и `tests/test_VIS04.py` — ожидаемый артефакт до коммита.

### Docker (после коммита)

Команда та же, после коммита:

```
98 passed, 2 deselected in 765.00s (0:12:45)
[exit code: 0]
```

`test_B13h.py` после коммита зелёный (артефакт untracked снят).

### Нативные проверки (после Docker)

```
lessons: 24
playbook pages: 5
bank pages: 9
env: lessons 24, slides 510
build_site_rc=0
design/tokens.json: OK
build_tokens_rc=0
```

## Расхождения со спекой

1. **Мотив 11.** В `narrative.md` §3 жирное название — «Что отчитывать: интервал, **а** не p»;
   в канонической таблице спеки Т.2 — «интервал, не p». Взял дословно из `narrative.md`
   (Т.2 и VIS-61 требуют дословное название; тест извлекает его из narrative), а в колонке
   «Обязательные подписи» оставил требуемый токен «интервал, не p» (заголовок `effect_ci`).
2. **Строка 9 каталога.** Каноническая таблица Т.2 для мотива 9 пишет «оси» без расшифровки,
   а VIS-61 требует для `aa_barometer` токен «доля ложных срабатываний» в строках с архетипом.
   Написал оси явно: «метод», «доля ложных срабатываний» (токен добавлен, ничего не удалено).
3. **VIS-62, backticked-имена.** Помимо 16 имён API/архетипов скилл в обратных кавычках
   называет не-API сущности: `course_viz`, роли `h0`/`h1`/`target`/`neutral`/`light`/`dark`/
   `accent`, параметры/значения `id`, `nominal`, тестовый помощник `vis6_problems`. В тесте
   для них явный список `NON_API_IDENTIFIERS`; любое другое backticked-имя, не входящее в
   `course_viz.__all__`, ловится (детектор `fake_arch`). Это не ослабление: все 16 API
   обязательны, подмена любого имени на несуществующее даёт проблему.
4. **`^specs/VIS-04\.md$` в `tests/test_ENV01.py`** уже была добавлена коммитом спеки
   `6d6e8fa`; добавил остальные 9 строк и общий комментарий — итого все 10 строк из спеки.
5. **Ассеты ролей.** Пункт про скилл вставлен как новый п. 3 после п. 2 с перенумерацией
   последующих пунктов; смысл ролей не менялся.
6. **Живой хост.** Перезапуск DSH и ручная проверка `course_cycle({task:"VIS-04", dryRun:true})`
   не выполнялись (состояние хоста, критерий 9 — ручной шаг формана); в текущей сессии
   каталог навыков уже показал `visual-design` после создания файла.
