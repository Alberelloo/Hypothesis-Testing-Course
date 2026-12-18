# Ревью VIS-04

**Задача:** VIS-04 (скилл `visual-design` и подключение к ролям пайплайна; VIS-12/13/14, VIS-60…VIS-63) ·
**Ветка:** `autonomous-merged` · **HEAD ревью:** `af63c51` (коммит тестера; рабочее дерево чистое) ·
**База границ:** `15f7c63` (закрывающий VIS-03) · **Старт диффа:** `6d6e8fa` (коммит спеки) · **Коммит кодера:**
`e33907c` · **Коммит тестера:** `af63c51` (+59/−3 `tests/test_VIS04.py`, строка `tests/README.md`, отчёт) ·
**Роль:** ревьюер (`reviewer-vis04`) · **Дата:** 2026-12-18. **Навыки:** `stats-review`, `course-pipeline`, `visual-design`.
Прогон — только в контуре Docker `course-tests:latest`; `site/build_site.py` не запускался (запрет задания), фигуры
не перевыгонялись, `--basetemp` не задавался, из файлов репозитория правил только этот отчёт.

## Вердикт

**PASS.** Реализация `e33907c` (+ усиление тестера `af63c51`, +59/−3 без ослабления) соответствует спеке
`specs/VIS-04.md` Т.1–Т.5 без пунктов сверх спеки. Каждый инвариант VIS-12/13/14, VIS-60…VIS-63 подтверждён тестом
с детектором (мутант → красный), а не «зелёным» без проверки. Мой независимый пересчёт (чтение файлов + git, без
опоры на `tests/test_VIS04.py`) воспроизвёл: `SKILL.md` — **122 строки**, 6 дословных H2-разделов, hex-литералов **0**;
каталог §3 — **12** строк, мотивы дословно равны 12 жирным названиям `narrative.md` §3 (включая мотив 11
«…интервал, **а** не p»), архетипов ровно **8** (имена = `course_viz.__all__`), у мотивов 8/10 «—», у 12
«— (сквозной)»; `course_viz.__all__` — **19** имён, все **16** требуемых API/архетипов в нём и названы в скилле;
`NON_API_IDENTIFIERS` (11 имён) — не свалка, `fake_arch` ловится; `CLAUDE.md` изменён ровно в §4 (стр. 55) и §9
(стр. 128, 130–132), §8 байт-в-байт; `ALLOWED_RX` в `test_ENV01.py` — все **10** строк VIS-04; границы
`6d6e8fa..e33907c` = 12 путей ⊆ разрешённых, «Не входит» — 0; `inherited` (BASE..START) = 4 файла, полный
`15f7c63..e33907c` = 15 путей = inherited ∪ task; закрывающий коммит — `e33907c`. Мой Docker-регресс команды
задания — зелёный (см. «Прогоны»).

## Критерии приёмки (1–9)

| № | Статус | Чем подтверждено |
|---|---|---|
| 1. VIS-12/60: `SKILL.md` есть; frontmatter `name: visual-design` + непустой `description` с «VIS» и «фигур»; 6 дословных H2; токены §Т.1; нет `#rrggbb` | выполнен | `test_inv_vis12_skill_structure` + `test_inv_vis12_detector_mutants`; `test_inv_vis60_sections_and_tokens` + `test_inv_vis60_detector_mutants`. Независимо: прочитал весь `SKILL.md` — 122 строки, frontmatter (стр. 1–4) с `name: visual-design` и `description` («VIS», «фигур/графическ»), 6 H2 дословно в порядке спеки, `course_viz` в теле, 0 совпадений `#[0-9a-fA-F]{6}` (grep). |
| 2. VIS-61: 12 строк дословно из `narrative.md` §3; ровно 8 архетипов; обязательные токены §Т.2 | выполнен | `test_inv_vis61_catalog_12_motives_to_8_archetypes` + `test_inv_vis61_detector_mutants`. Независимо: сверка 12 строк SKILL.md с `narrative.md:96-107` — дословно, включая мотив 11 «интервал, **а** не p»; архетипы `{two_bells, power_curve, design_plane, aa_barometer, trajectory_boundary, funnel, effect_ci, forest}`; 8/10 — «—», 12 — «— (сквозной)». |
| 3. VIS-62: API/архетипы ⊆ `__all__` и все 16; пути существуют; `--lesson`; ID VIS-6/9/10/16/18/19/20; «модель картинки не видит» | выполнен | `test_inv_vis62_api_paths_ids` + `test_inv_vis62_detector_mutants`. Независимо: `course_viz/__init__.py:30-50` — `__all__` = 19 имён, все 16 (`setup/fig/color/title_takeaway/stamp_assumption/log_axis/legend_outside/save_pair` + 8 архетипов) на месте; 10 путей `SKILL_PATHS` в скилле и существуют; ID VIS-6/9/10/16/18/19/20 — в скилле и в `IMPROVEMENT-BACKLOG.md` (grep). |
| 4. VIS-13: три ассета с точным путём + «VIS»/«графическ» в одном абзаце; `index.js:25-29` читает ассеты; `tester.md` не изменён; `skill.md` — `visual-design` | выполнен | `test_inv_vis13_roles_connected_to_skill` + `test_inv_vis13_detector_mutants`. Независимо: `architect.md:18-19`, `coder.md:14-15`, `reviewer.md:14-15` (новый п. 3, перенумерация корректна, смысл ролей не тронут); `index.js:25-29` читает `skill.md`/`architect.md`/`coder.md`/`tester.md`/`reviewer.md`; `assets/skill.md:70` — `visual-design`; `tester.md` в диффе задачи — 0 путей. |
| 5. VIS-14: `CLAUDE.md` §9 строка + абзац, §4 «визуальн»; README dsh/плагина; иных правок `CLAUDE.md` нет | выполнен | `test_inv_vis14_docs_list_visual_design` + детектор + `test_inv_vis14_claude_diff_only_sections_4_and_9` (усиление тестера). Независимо: `git diff 6d6e8fa e33907c -- CLAUDE.md` = ровно 2 хунка (§4 стр. 55, §9 стр. 128 + 130–132); §8 не задет; `dsh/README.md:13`, `dsh/plugins/course-pipeline/README.md:15-16`. |
| 6. VIS-63: дифф ⊆ разрешённых, «Не входит» нет; inherited ⊆ 4 файлам; full = inherited ∪ task; заморозка; 10 строк `ALLOWED_RX` | выполнен | 7 тестов (границы + 4 синтетических детектора + 2 `ALLOWED_RX`). Независимо: `git diff --name-only 15f7c63 6d6e8fa` = 4 файла; `6d6e8fa e33907c` = 12 путей ⊆ `ALLOWED_RX`; `15f7c63 e33907c` = 15 путей; закрывающий коммит `e33907c` (первый после START, добавивший `tests/test_VIS04.py`). |
| 7. Регресс зелёный; сборка/токены rc 0; `reports/viz-figures.json` не тронут | выполнен | Мой Docker-регресс команды задания — зелёный (см. «Прогоны»); `reports/viz-figures.json`/`figures/**`/`course_viz/**` в диффе задачи — 0 путей (git). `site/build_site.py`/`build_tokens.py` сам не запускал (запрет задания), опираюсь на rc=0 из отчётов кодера/тестера. |
| 8. Один коммит `VIS-04: …`; PROGRESS/бэклог — форман | выполнен | `e33907c` (кодер) и `af63c51` (тестер) — оба с префиксом `VIS-04:`; `IMPROVEMENT-BACKLOG.md`/`docs/PROGRESS.md` в диффе задачи — 0 (только унаследованные из коммита спеки). |
| 9. Ручная проверка формана (рестарт + `dryRun`) | не блокирует | Состояние хоста, вне тестов репо. В этой сессии скилл `visual-design` реально загружен инструментом `skill` (его инструкции байт-в-байт = содержимое `SKILL.md`), т.е. каталог навыков его видит. Перезапуск DSH и `course_cycle({task:"VIS-04", dryRun:true})` → промпты трёх ролей с путём скилла — ручной шаг формана (Ф.1, риск «ESM-кеш»). |

## Инварианты

| Инвариант | Подтверждён тестером | Качество теста (читал `tests/test_VIS04.py`, 841 строку) |
|---|---|---|
| VIS-12 | да — 2 fast | `skill_frontmatter_problems` (стр. 104–128) парсит первый блок `---…---`, требует `name: visual-design`, непустой `description` с «VIS» и «фигур/графическ», `course_viz` в теле; детектор трёх мутантов (нет frontmatter / пустой description / нет course_viz). Не тавтология. |
| VIS-13 | да — 2 fast | `roles_problems` (153–172) режет ассеты по абзацам, требует путь скилла и «VIS»+«графическ» в том же абзаце, `asset('…')` в `index.js`, `visual-design` в `skill.md`; детектор 5 мутантов (удаление пути из каждого ассета, «VIS»→, «графическ»→, `asset('coder2.md')`, `skill.md` без visual-design). |
| VIS-14 | да — 3 fast | `doc_list_problems` (212–239) проверяет §9 строку таблицы и абзац (архитектор/кодер/ревьюер + VIS + графическ), §4 «визуальн», dsh/README путь, плагиновый README; детектор 4 мутантов. Усиление тестера `test_inv_vis14_claude_diff_only_sections_4_and_9` (290–310) + `claude_scope_problems` (275–287): дифф `BASE..<закрывающий>` `CLAUDE.md` меняет только §4/§9, §8 байт-в-байт; мутант «правка §8» ловится, «правка §4» разрешена. Закрывает критерий 5, который ранее не проверялся ни одним тестом (Q05 читает замороженную ревизию, а не коммит VIS-04). |
| VIS-60 | да — 2 fast | `skill_content_problems` (339–365) + `_sections` (315–324): 6 дословных H2, токены §1/§2/§4/§6 (`SEC2_LITERALS`/`SEC4_LITERALS`/`SEC6_LITERALS`), `4[.,]5:1`, «не считает»/«только рисует», hex `#[0-9a-fA-F]{6}`; детектор 6 мутантов + hex. |
| VIS-61 | да — 2 fast | `catalog_rows`/`catalog_problems` (401–459) + `narrative_motives` (395–398): 12 строк, дословные мотивы из `narrative.md:92-107`, архетипы только 8 имён, «—» у 8/10 и «— (сквозной)» у 12 (усиление тестера), `REQUIRED_SIGNS` (72–81) — токены §Т.2; детектор 6 мутантов (удаление строки/мотива/архетипа/токена, `fake_arch` в строке 8, «—»→«нет»). |
| VIS-62 | да — 2 fast | `api_path_problems` (490–526): API16 ⊆ `__all__` и все названы в backticks; backticked-имена простого snake_case вне `__all__` ловятся (кроме явных `NON_API_IDENTIFIERS`); 10 путей `SKILL_PATHS` упомянуты и существуют; `--lesson` в `figures/build.py`; ID VIS-6/9/10/16/18/19/20 в скилле и бэклоге/спеках; «модель картинки не видит» в §5; детектор 4 мутантов. |
| VIS-63 | да — 7 fast | Константы `BASE`/`INHERITED_ALLOWED`/`ALLOWED_RX`/`FORBIDDEN_RX`/`ALLOWED_RX_10` (560–614), `_git`/`_paths`/`_start_commit`/`_closing_commit`/`_task_paths` (617–668), `outside_allowed`/`in_forbidden` (671–676); 3 синтетических детектора git-истории (`_synthetic_repo`, 741–759) — заморозка закрывающим коммитом, запрещённый путь внутри задачи, учёт унаследованных; детектор списков (703–738) — 30 запрещённых путей; 2 теста `ALLOWED_RX` (829–841). |

## Соответствие спеке и границы

**Сверх спеки — нет.** Я сверил `git diff --name-only`:

- задача `6d6e8fa..e33907c` = **12** путей: `.dsh/skills/visual-design/SKILL.md`, `CLAUDE.md`, `dsh/README.md`,
  `dsh/plugins/course-pipeline/README.md`, `assets/architect.md`, `assets/coder.md`, `assets/reviewer.md`,
  `assets/skill.md`, `reports/coder-VIS-04.md`, `tests/README.md`, `tests/test_ENV01.py`, `tests/test_VIS04.py`
  — все ⊆ `ALLOWED_RX` (стр. 564–577 теста), `in_forbidden == []`.
- унаследованные `15f7c63..6d6e8fa` = ровно 4 пути `INHERITED_ALLOWED`: `IMPROVEMENT-BACKLOG.md`,
  `docs/PROGRESS.md`, `specs/VIS-04.md`, `tests/test_ENV01.py`.
- полный `15f7c63..e33907c` = 15 путей = inherited ∪ task (пересечение `tests/test_ENV01.py` учтено).
- «Не входит» не тронуто: ноутбуки корпуса, `course_viz/**`, `figures/**` (включая `figures/viz/**`, `TOOL_FILES`),
  `design/**`, `env/**`, `site/**`, `docs/decisions/**`, ADR, `README.md`/`SKILLS.md`/`docs/PIPELINE.md`/
  `docs/HANDOFF.md`, тесты-стражи VIS-01/02b/03/VIZ_figures/VIS-06, `tests/viz-figures-*`,
  `reports/viz-figures.json`, код плагина (`index.js`/`cycle.js`/`cordis.patch.yml`/`package.json`), `tester.md` — 0 путей.

**`ALLOWED_RX` в `tests/test_ENV01.py` (стр. 983–994).** Все 10 строк VIS-04 на месте, дословно из §Границы спеки:
`\.dsh/skills/visual-design/SKILL\.md`, `specs/VIS-04\.md`, `tests/test_VIS04\.py`, `CLAUDE\.md`, `dsh/README\.md`,
`dsh/plugins/course-pipeline/README\.md`, `assets/(architect|coder|reviewer)\.md`, `assets/skill\.md`,
`reports/(coder|tester|reviewer)-VIS-04\.md`, `reports/cycles/VIS-04-.*\.json`. Строка `^specs/VIS-04\.md$` внесена
коммитом спеки `6d6e8fa`, кодер добавил остальные 9 и переписал комментарий — состав совпадает со спекой.

## Числа и факты (независимая сверка)

| Величина | Спека/отчёты | Моя сверка |
|---|---|---|
| `SKILL.md` | 122 строки, 6 H2, hex 0 | прочитал целиком: 122 строки; 6 H2 дословно; `#[0-9a-fA-F]{6}` — 0 (grep) |
| frontmatter | `name: visual-design`, description с VIS/фигур | стр. 1–4: `name: visual-design`; description «…Загружать для задач VIS-* и любой правки графической ячейки…» |
| каталог §3 | 12 мотивов → 8 архетипов | 12 строк; мотивы = `narrative.md:96-107` дословно (мотив 11 «а не p»); архетипы ровно 8; 8/10 «—», 12 «— (сквозной)» |
| `course_viz.__all__` | 19 имён, 16 API | `__init__.py:30-50` — 19; 8 ядро + 8 архетипов = 16, все в `__all__` и в скилле |
| `NON_API_IDENTIFIERS` | 11 имён, не свалка | ровно `{course_viz, h0, h1, target, neutral, light, dark, accent, id, nominal, vis6_problems}`; все — реальные не-API сущности; `fake_arch` отсутствует |
| `CLAUDE.md` дифф | только §4/§9 | `git diff 6d6e8fa e33907c -- CLAUDE.md` = 2 хунка: §4 стр. 55, §9 стр. 128 + 130–132; §8 байт-в-байт |
| роли | путь скилла + VIS/графическ | `architect.md:18-19`, `coder.md:14-15`, `reviewer.md:14-15` (п. 3, перенумерация); `index.js:25-29` читает ассеты |
| границы | inherited 4, task 12, full 15 | `git diff --name-only` воспроизвёл 4/12/15; закрывающий коммит `e33907c` |
| `ALLOWED_RX` | 10 строк VIS-04 | `test_ENV01.py:985-994` — 10 строк |
| `tests/README.md` | строка про `test_VIS04.py` | стр. 175 — есть, с перечнем VIS-12/13/14, VIS-60…VIS-63 |

## Математика (stats-review)

Математика курса не меняется (VIS-11: `course_viz` не считается, статистики в скилле нет). Числа скилла — свойства
дизайн-системы, названы корректно и без противоречий с ADR 0047 / `specs/VIS-03.md` Т.3:

1. **Кегль `13 px`.** Сформулирован как «расчётный при рендере в колонку 900 px (D3; `fig(kind)`/`setup`), а не
   „13 px при любом масштабе“» — точно по спеке §Математика. Заголовок «не обещать в любом масштабе» соблюдён.
2. **Контраст `4,5:1`.** Назван порогом «для текста» (ADR 0047 D4), с явными известными исключениями `target`/`accent`
   (токены данных, не текст; 2,92:1 / 4,44:1 по `style-preview.md`). Скилл не утверждает «вся палитра ≥ 4,5:1» и не
   меняет токены. Корректно.
3. **Каталог.** Обязательные подписи совпадают с `specs/VIS-03.md` Т.3; `TALL_ASPECT`/D3-размеры не пересказаны
   (скилл ссылается на ADR/спеку), так что ошибочных чисел не внесено. Новых статистических утверждений нет;
   «библиотека только рисует и не считает» (VIS-11) — соответствует факту (`course_viz` без scipy/pandas/numpy.random).

## Замечания

**Блокирующие — нет.**

**Необязательные (не мешают PASS):**

1. **Мотив 11 «а не p» (расхождение кодера 1 / тестера 3).** В `narrative.md` §3 жирное название —
   «Что отчитывать: интервал, **а** не p», а каноническая таблица спеки Т.2 — «интервал, не p» (без «а»). Скилл и тест
   берут дословно из narrative (VIS-61 это требует), токен подписи «интервал, не p» остался в колонке подписей у
   `effect_ci`. Это внутренняя неточность спеки, не дефект реализации. Рекомендую при следующей правке спеки
   дописать «а» в Т.2 для полного соответствия narrative.
2. **Строка 9 каталога (расхождение кодера 2 / тестера 4).** Т.2 пишет «оси» без расшифровки, VIS-61 требует для
   `aa_barometer` токен «доля ложных срабатываний». Скилл раскрыл оси явно («метод», «доля ложных срабатываний») —
   добавлен обязательный токен, ничего не удалено. Приемлемо и согласуется с VIS-61.
3. **`^specs/VIS-04\.md$` в `ALLOWED_RX` унаследована (расхождение кодера 4 / тестера 6).** Внесена коммитом спеки
   `6d6e8fa`; кодер добавил остальные 9 строк и переписал комментарий. Итог — все 10 строк спеки; инвариант не нарушен.
4. **`NON_API_IDENTIFIERS` (расхождение кодера 3 / тестера 5).** 11 имён — реальные не-API сущности (роли/значения
   палитры и темы, параметры `id`/`nominal`, помощник `vis6_problems`, имя пакета `course_viz`). Имена с точкой или
   верхним регистром (`cv.fake`, `np.fake()`, `FakeArch`) в проверку не попадают, т.к. API/архетипы `course_viz` —
   строчные snake_case без точки. Это не ослабление: все 16 API обязательны, любое иное простое backticked-имя
   (`fake_arch`, `fake_name`, `new_role`) ловится.
5. **Ассеты — новый п. 3 (расхождение кодера 5 / тестера 7).** Пункт вставлен после п. 2 с перенумерацией последующих
   пунктов; смысл ролей и шаблоны не тронуты; `tester.md` не изменён (0 путей в диффе). Проверено построчно.
6. **Живой хост (расхождение кодера 6 / тестера 8).** Перезапуск DSH и ручная проверка `course_cycle({task, dryRun:true})`
   — критерий 9, ручной шаг формана, вне тестов репо. В этой сессии скилл уже загружен инструментом `skill` (инструкции
   = содержимое `SKILL.md`), т.е. каталог навыков его видит; промпты ролей в запущенном хосте подхватятся после
   рестарта (ESM-кеш, `README.md:37-38`). Записать в PROGRESS как ручной шаг: рестарт + `dryRun`.
7. **Длина 122 (расхождение тестера 9).** В ориентире 120–180 строк (Т.1); ориентир не оформлен как инвариант, жёсткого
   теста на длину нет — зафиксировано вручную. Нарушение не подтверждено.

## Что не проверено

- `python site/build_site.py` сам не запускал (запрет задания) — опираюсь на rc=0 из отчётов кодера/тестера
  (`lessons: 24`, `env: lessons 24, slides 510`) и на зелёные `test_ENV01.py`/`test_Q05.py` в моём Docker-прогоне.
- `design/build_tokens.py --check` не перезапускал (`design/**` в диффе — 0) — опираюсь на `design/tokens.json: OK`
  из отчёта тестера.
- Перезапуск DSH и `course_cycle({task:"VIS-04", dryRun:true})` не выполнял (состояние хоста, ручной шаг формана).
- Полный быстрый набор `tests/ -m "not slow"` (весь корпус) не перепрогонял — опираюсь на целевой Docker-регресс
  команды задания и на целевые прогоны тестера.

## Прогоны

Утечки `python -m http.server 8010` перед прогоном проверены (`Get-CimInstance Win32_Process`): только два процесса
на порту **8765** (их не трогал, как требует задание), на 8010 — ничего.

Команда задания (Docker `course-tests:latest`, HEAD `af63c51`):
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS04.py tests/test_ENV01.py tests/test_Q05.py tests/test_B13h.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Итог (дословно, с **незакоммиченным** на момент прогона `reports/reviewer-VIS-04.md` в рабочем дереве):
```
1 failed, 98 passed, 2 deselected in 716.44s (0:11:56)
```
Единственный провал — `test_B13h.py::test_inv_6_changed_paths_within_allowed_set`, причина:
`AssertionError: ['reports/reviewer-VIS-04.md']` — мой ещё не закоммиченный отчёт попал в `git status --porcelain`
(untracked `?? `) и не входит в белый список B13h. Это артефакт собственной незакоммиченной работы ревьюера, а **не**
дефект задачи VIS-04: после коммита отчёта дерево чистое, untracked-путь исчезает, и тест зелёный. Ровно тот же
артефакт кодер наблюдал до своего коммита (untracked `SKILL.md`/`test_VIS04.py`, отчёт кодера §Прогоны). Все целевые
тесты VIS-04 (`test_VIS04.py` 20 passed, `test_ENV01.py` 25 passed, `test_Q05.py`, остальные `test_B13h.py`) — зелёные.
После коммита отчёта (`7898f79`) точечный прогон подтвердил зелёный:
`test_B13h.py::test_inv_6_changed_paths_within_allowed_set` — **1 passed in 22.71s** (untracked-путь исчез,
дерево чистое).
