# Ревьюер VIS-18 — удешевить контур проверок (лёгкий режим)

**Задача:** VIS-18 (`specs/VIS-18.md` c53950a), ветка `autonomous-merged`, HEAD на входе `1867032`
(кодер `79ae154` + `e7daf2a`, тестер `1867032`). **Режим:** лёгкий (чтение диффа/кода + точечные прогоны;
решение заказчика «проверяем только то, что делаем»: полный набор, агрегаторы (исполнение), Chrome/браузер,
Docker-серии и перевыгонка фигур **не запускались**).

## Вердикт: **FIX** (один пункт; всё остальное — без замечаний, блокирующих PASS)

Блокирует PASS ровно одно: в `tests/test_VIS16.py::test_inv_vis150_env01_allowlist_exact` вместе со
счётчиками удалён лишний assert-блок «VIS-135/136 ≠ `d9d7f07`» (ре-бейзлайн каскада VIS-19). Спека
(§4 Т.2.2) перечисляет, что снять; этот блок в перечень не входит, VIS-158.4 прямо называет VIS-150 среди
инвариантов, чьи ключевые assert-пороги не сняты, а отчёт кодера удаление не упоминал (нашёл тестер).
Правка механическая и безопасная (блок проходит на текущем дереве — см. ниже). После возврата блока — **PASS**
без иных правок.

## Критерии → доказательство → статус

| Критерий | Доказательство (что проверено) | Статус |
|---|---|---|
| **VIS-155.1** реестр == `ALLOWED_RX` (454/454, порядок), `BLOCKS` валиден | Независимый скрипт (`.venv-tests`, импорт `tests/allowlist_registry`): `ALLOWED_RX 454 unique 454 BLOCKS 35 flatten==ALLOWED_RX True`, `registry_problems(live) == []`; чтение `allowlist_registry.py` (§ функции `allowed_rx_of`, `_registry_validity_problems`, `_literal_tokens`, `_format_problems`, `_compare_problems`, `registry_problems`) | подтверждён |
| **VIS-155.2** `FROZEN` == дедуп `f4a19f6` (439, порядок первого вхождения); базы ⊆ FROZEN | Скрипт: `f4a19f6 n 460 unique 439 FROZEN 439 FROZEN==dedup True`; `test_vis155_frozen_is_dedup_of_baseline` зелёный в прогоне | подтверждён |
| **VIS-155.3** блок `VIS-18` = 15 строк §2.3, последний; свои блоки 09e/09f/15/16/19/20 на месте | Скрипт: `VIS-18 block last VIS-18 15`; `block_problems(live, n) == []` для VIS-09e 4, VIS-09f 4, VIS-15 5, VIS-16 4, VIS-19 5, VIS-20 4, VIS-18 15; дифф `test_ENV01.py` (`--ignore-cr-at-eol`) = +15/−21, добавленные строки = блок §2.3 | подтверждён |
| **VIS-155.4** «новая задача VIS-99 → зелёный у всех обёрток» | Код `test_vis155_new_task_passes_without_foreign_guard_edits` (вкл. правку тестера `1867032`: копия модуля `allowlist_registry` с блоком VIS-99 через `sys.modules`, вызовы `test_VIS19._env01_problems`/`test_VIS20._env01_vis20_problems`, контроль «со штатным реестром — красный»); тест зелёный; обёртки `test_VIS09e._env01_guard_problems`/`test_VIS15._env01_allowlist_problems` принимают `blocks=` | подтверждён |
| **VIS-155.5** детекторы (лишняя/дубль/удаление/комментарий/`# mutant`/перестановка/не-литерал) | Чтение `registry_problems`: `_compare_problems` (лишние/недостающие/дубли/перестановка), `_format_problems` (комментарий внутри блока, неканонический комментарий перед блоком), `allowed_rx_of` → `None` для не-литерала; `test_vis155_detectors_registry_red_on_mutants` зелёный | подтверждён |
| **VIS-155.6** в live-стражах нет точных счётчиков/списков, есть `allowlist_registry` | Диффы `test_VIS15/16/19/20/09e/09f`: счётчики `(N, 0)`, `== 26/32`, `expected_*` сняты, стражи читают реестр; `test_vis155_live_guards_have_no_exact_counters` зелёный; независимый AST-скан тестера (отчёт §2) | подтверждён |
| **VIS-156.1** `tool_sha()` == пересчёт == 24 манифеста; `tool_sha_of` ловит подмену | Скрипт: `tool_sha 732dc7b66bb122fc4b1f5a2e278c6cd950148d7de8e1833ba1e22684c7791458`; `_facts.py` читает `figures/build.py::TOOL_FILES`, формула `_env_hashes`; `test_vis156_tool_sha_from_sources` зелёный (24 манифеста, мутант sha → другое значение, KeyError) | подтверждён |
| **VIS-156.2** `figure_sha('l02','c100')`/`('l16','gen026')` == манифест == файлы; в `_facts.py` нет 64-hex | Скрипт: c100 `8d1c9348…6322`/`bac75f2b…1ef1`, gen026 `e6af8187…0db8`/`b8e175fa…ff85`; `64hex in _facts False`; `figure_sha` сверяет sha файлов с манифестом (`AssertionError` с slug/cell/стороной); `test_vis156_figure_sha_manifest_and_disk` зелёный | подтверждён |
| **VIS-156.3** `report_totals`/`report_fingerprint` — пересчёт из манифестов (не из отчёта), `lesson_counts`, `violation_limits` | Скрипт: totals `{23,203,197,6,35,400,25,1244}`, fingerprint `863d7cf4…df6b` == отчёт, `lesson_counts('l02') {'static_figures': 18, 'interact_sets': 2}`, `violation_limits` по 7 ключей на l06/l07/l09; `report_totals` вызывает `viz.manifest_totals`, `report_fingerprint` — `viz.fingerprint_of`; тесты зелёные | подтверждён |
| **VIS-156.4** `adr_revision(47)==13`, `(34)==8` из шапок; пины VIS-22/25/73/84/85/86/87 через `_facts`; мутанты шапки/подмены вызова красные | Скрипт: `adr 13 8`; `_facts.adr_revision_of` — первое `ревизия N` в первых 5 строках, `ValueError`; диффы `test_VIS01/09a/09b/11/16/19/20`: пины читают `adr_revision(47|34)`; `test_vis156_adr_revision_from_header_and_pins` зелёный (вкл. исполнение мутанта VIS-22 с `adr_revision(34)`) | подтверждён |
| **VIS-156.5** `corpus()` = 24/512/502/22-16/30-18; константы 09b/09c/09d/09e/09f, `PILOT_DECK` test_VIS19 — из `corpus()`; `PILOT_DECK` test_VIS20 — снимок | Скрипт: `corpus {'lessons': 24, 'reading_slides': 512, 'deck_slides_total': 502, 'pilot_deck': {'l02': 22, 'l16': 16}, 'pilot_reading': {'l02': 30, 'l16': 18}}`; диффы — присваивания `__import__('_facts').corpus()[...]`; `PILOT_DECK = {'l02': 22, 'l16': 16}` остался только в `test_VIS20.py`; тест зелёный | подтверждён |
| **VIS-156.6** нет старых 64-hex/литералов фактов в live-файлах; в пин-функциях нет `'ревизия 8…13'` | Диффы потребителей (TOOL_SHA, C100/GEN026, REPORT_TOTALS, VIOLATION_LIMITS, READING_SLIDES/DECK/PILOT, ревизии — везде `_facts`); `test_vis156_no_stale_literals_in_live_files` зелёный; старые 64-hex — только в `test_VIS18.py` (снимок для детекторов) | подтверждён |
| **VIS-156.7** `report_totals`/`report_fingerprint` не читают отчёт; мутант отчёта — красный | `inspect.getsource` без `report()`; `_facts.report_totals()` не зависит от monkeypatch `report()` (тест зелёный); мутант `totals` ловится `vis13.report_totals_problems`; мутант `fingerprint` ловится существующим `test_VIZ_figures::test_inv_vis46_detector_stale_fingerprint_and_manifest_change_caught` (файл не менялся) | подтверждён (см. замечание о слабой дизъюнкции в `test_vis156_facts_sources_are_clean`) |
| **VIS-157.1** 7 агрегаторов: модульный `pytestmark = pytest.mark.aggregator`, diff от `f4a19f6` ровно +1 строка | `git diff -U0 f4a19f6..1867032 -- <7 файлов>`: у каждого ровно `+pytestmark = pytest.mark.aggregator`, удалений нет; `test_vis157_aggregators_marked_one_line` зелёный | подтверждён |
| **VIS-157.2–3** маркер зарегистрирован в `conftest.py::pytest_configure`; чужие файлы без маркера | Дифф `tests/conftest.py` (+4 строки, `addinivalue_line("markers", "aggregator: …")`); `test_vis157_marker_registered_and_only_aggregators_use_it` зелёный (AST по всем `tests/test_*.py`) | подтверждён |
| **VIS-157.4** README/PIPELINE: быстрая команда, `-m aggregator`, контуры, TEMP-правило; нет быстрой команды `-m "not slow"` без `and not aggregator` | Диффы `tests/README.md` (раздел «Контуры прогонов (VIS-18)», строка 13, «Быстрый набор», строка про вложенные прогоны, история VIS-18) и `docs/PIPELINE.md` (раздел «Контуры проверок (VIS-18)», п. 5 контроля формана); `test_vis157_docs_contain_contours_commands_and_temp_rule` зелёный | подтверждён |
| **VIS-157.5–6** детекторы маркера/регистрации; поведение pytest `-m` (collect) | `test_vis157_detectors_marker_and_registration` и `test_vis157_pytest_m_selects_and_excludes_aggregator` (подпроцесс `--collect-only` по `test_B17a.py`: `not slow and not aggregator` → rc 5, `aggregator` → rc 0) зелёные в моём прогоне; полный collect тестера: 5260/5717 fast, 290/5717 aggregator (7 файлов), `test_B30.py -m "not slow"` → 79/88 rc 0 | подтверждён |
| **VIS-158.1** дифф VIS-18 ⊆ §2.1 + учётные; обязательные пути на месте; запрещённые не в диффе | `git diff --name-status c53950a..1867032`: 37 путей — все из §2.1 + `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md` (учётные, из коммита спеки); `tests/test_VIS136.py` не изменён; ноутбуки/`figures/`/`env/`/`design/`/`site/`/`course_viz/`/`docs/decisions/` отсутствуют | подтверждён |
| **VIS-158.2** frozen-снимки `test_VIS135/136` байт-равны `f4a19f6` | `test_vis158_frozen_snapshot_guards_equal_baseline` зелёный (AST + исходный сегмент для `_env01_problems`, `_vis09e_rebaseline_problems`, `_vis09f_rebaseline_problems`, `test_VIS136._env01_problems`); дифф `test_VIS135.py` — только live-блок 1202–1221 | подтверждён |
| **VIS-158.3** прежние детекторы живы и красные на мутантах | Мой прогон: `test_VIS15::test_inv_vis142_env01_allowlist`, `test_VIS16::vis150_*` (3), `test_VIS09e::inv_127`, `test_VIS09f::vis146` — passed; `test_vis158_old_detectors_alive` (callable + реестровые мутанты красные) зелёный; `test_VIS20::test_vis173` (3 мутанта ENV01) и VIS-135 `-k vis136_detector` — по логам тестера (Docker `11 passed`, нативно `2 passed`) | подтверждён |
| **VIS-158.4** ни один инвариант не удалён/не ослаблен; число test-функций ≥ базы; ключевые assert-пороги (в т.ч. VIS-150) не сняты | `test_vis158_test_functions_not_removed` зелёный; скан удалённых `assert`-строк: все снятия — либо нормативно (счётчики/списки/снимки PRE_F2, §4 Т.2.2), либо заменены эквивалентом (`_facts`, `corpus()`, `adr_revision`), **кроме одного**: блок «VIS-135/136 ≠ d9d7f07» в `test_inv_vis150_env01_allowlist_exact` (test_VIS150) удалён без основания | **НЕ подтверждён в одном пункте → FIX** |
| **VIS-158.5** ENV01E зелёные; сборка сайта rc 0 | `test_vis158_env01e_and_build_green(built_site)` зелёный в моём прогоне (вызывает `test_ENV01E_diff_within_whitelist` и `test_ENV01E_build_site_functions_unchanged`, `built_site.proc.returncode == 0`, манифест == `corpus()`); тестер: `python site/build_site.py` rc 0, `env: lessons 24, slides 512` | подтверждён |

## Обязательная правка (FIX)

1. **`tests/test_VIS16.py::test_inv_vis150_env01_allowlist_exact`** — вернуть удалённый блок (база `f4a19f6`,
   строки 1128–1132) в `test_inv_vis150_env01_allowlist_exact` после строки 1109
   (`assert aa is not None and vis15._env01_allowlist_problems(cur_src, aa) == []`), перед проверкой README:

   ```python
       # VIS-19: test_VIS135/136 — ре-бейзлайн каскада (разрешённые узлы — GUARD_ALLOWED; проверка в test_inv_vis148)
       for rel in ('tests/test_VIS135.py', 'tests/test_VIS136.py'):
           base = _git_bytes(BASE, rel)
           assert base is not None and _sha_bytes(base) != _sha_bytes((ROOT / rel).read_bytes()), \
               f'{rel}: VIS-19 должен был его ре-бейзлайнить'
   ```
   `BASE = 'd9d7f07'`, `_git_bytes`/`_sha_bytes` в файле остались (используются в других тестах). Блок проходит
   на текущем дереве: `git diff --stat d9d7f07..HEAD -- tests/test_VIS135.py tests/test_VIS136.py` — оба файла
   отличаются от базы (87 и 47 изменённых строк). Возврат блока не требует иных правок кода.
2. **`reports/coder-VIS-18.md`** — отразить факт: в круг 2 блок возвращён (в разделе «Расхождения»/«Что сделано»
   указать, что при переводе VIS-150 на реестр блок был снят по ошибке и восстановлен); отчёт должен
   соответствовать коду.
3. **Прогоны после правки** (лёгкий контур, TEMP/TMP/TMPDIR=`site_out/vis18/tmp`):
   `tests/test_VIS16.py -k "vis150"` (3 passed, ~2 с) и `tests/test_VIS18.py -m "not slow and not aggregator"`
   (24 passed, ~16 с); логи — в отчёт круга 2 (кодер/тестер).

Иных правок для PASS не требуется.

## Оценка расхождений (тестер §8, кодер §7)

**Блокирующее**

- **Тестер (1) / кодер (4.3): `test_VIS16::test_inv_vis150_env01_allowlist_exact` — удалён блок «VIS-135/136 ≠ d9d7f07».**
  Это ослабление VIS-150 (и каскада VIS-19) сверх спеки: §4 Т.2.2 не перечисляет этот ассерт среди снимаемых,
  VIS-158.4 называет VIS-150 среди защищённых инвариантов. По существу инвариант «VIS-19 ре-бейзлайнил
  VIS-135/136» сейчас ещё покрыт `test_VIS19::_cascade_problems` (сравнение с `SPEC_COMMIT=3595b99`; для этих двух
  файлов `git diff --stat d9d7f07 3595b99 -- tests/test_VIS135.py tests/test_VIS136.py` пуст, т.е. проверка
  эквивалентна) — поэтому дыры в покрытии нет, но нормативное требование «не удалять сверх спеки» нарушено,
  и правка тривиальна → FIX (вернуть). См. «Обязательная правка».

**Замечания (не блокируют PASS; учесть/убрать при случае)**

1. **Тестер (2) / кодер (7.5): исключение untracked `specs/VIS-17.md` в `test_inv_vis148_boundaries_and_frozen_areas`.**
   Узкое исключение одного untracked-пути (`if p == 'specs/VIS-17.md': continue`), не затрагивает содержание
   курса; вынуждено параллельной незакоммиченной спекой VIS-17 в общем рабочем дереве. Принять как временное;
   **снять после коммита/закрытия VIS-17** (после коммита файл tracked и исключение само перестаёт влиять, но
   лучше удалить строку; в VIS-17 не переносить — там своя спека). Формально — правка `test_VIS16.py` вне
   названного в §2.1 перечня, но она не ослабляет live-стражи allowlist/фактов.
2. **Тестер (3): слабая дизъюнкция в `test_vis156_facts_sources_are_clean`** (строка 552:
   `assert vis13.report_totals_problems(bad) or bad['fingerprint'] != _facts.report_fingerprint()` — второе
   слагаемое тривиально истинно, т.к. `bad['fingerprint']` заменён на `'0'*64`). Дыры нет: сильная проверка
   `vis13.report_totals_problems(bad_rep)` есть в `test_vis156_report_totals_fingerprint_and_lesson_counts`,
   а устаревший `fingerprint` ловит существующий детектор `test_VIZ_figures::test_inv_vis46_detector_stale_fingerprint_and_manifest_change_caught`.
   Рекомендация: заменить дизъюнкцию на `assert viz.fingerprint_problems(bad, _facts.report_fingerprint())`.
3. **Кодер (4.4) / тестер (4): заморозка окна `test_VIS20::test_vis173`.** Не ослабление: тест был красен уже на
   `c53950a` из-за учётного closing-коммита VIS-20 (`f4a19f6`), т.к. `full_paths` брал живой HEAD. Окно
   заморожено на последнем коммите `VIS-20:` с неучётными путями, учётные `IMPROVEMENT-BACKLOG.md`/`docs/PROGRESS.md`
   исключены; первичная проверка VIS-173 (дифф ⊆ §2, запрещённые пути, байт-равенства фигур/runner/TOOL_FILES,
   счётчики слоёв, ADR, 3 мутанта ENV01) сохранена; `tests/test_ENV58.py` убран из frozen-списка законно
   (VIS-18 переводит `C100_SHA256` на `_facts.figure_sha`). Замечание на будущее: `_adr_problems` в test_VIS20
   по-прежнему пинит строку 13 истории и `ревизия {rev47}` для VIS-22 — смена ревизии ADR потребует правки
   и этого стража (одно место, как и отмечено кодером).
4. **Кодер (4.1–4.2) / тестер (1–2): 35 блоков и комментарии в литерале.** Приемлемо: `FROZEN` == дедуп `f4a19f6`
   по порядку и составу (439), собственные блоки VIS-09e/09f/15/16/19/20 целые (4/4/5/4/5/4), суффиксные имена
   (`VIS-09a-close`, `VIS-07-close`, `VIS-10`+`ENV-68`+`VIS-10-close`, `VIS-03`/`VIS-04`, `VIS-135-impl`) —
   деталь разбиения, не влияющая на покрытие. Комментарии: реализация **строже** спеки (комментарий допустим
   только в регионе `ENV-base` и как канонический заголовок `BLOCK_COMMENTS[name]`), поэтому детекторы
   `test_VIS16` (комментарий перед `^specs/VIS-16/19/20\.md$`) остаются красными. Следствие для будущей задачи:
   комментарий-заголовок нового блока нужно вносить в `BLOCK_COMMENTS` (без комментария достаточно `BLOCKS` +
   литерала — VIS-99 это проверяет); стоит дописать это в правило README (сейчас не упомянуто).
5. **Кодер (4.3): `violation_limits()` — 7 ключей из 11 у slug.** Это ровно проекция, которую пинил
   `VIOLATION_LIMITS` (`test_VIS07`); спека Т.3 так и формулирует («{slug: {7 ключей}}»). Не ослабление.
6. **Кодер (4.4) / тестер (8.7): `test_VIS18` пинит `adr_revision(47)==13`, `(34)==8`, числа `corpus()`.**
   Осознанный снимок «текущего дерева» (VIS-156.4/5), в одном файле; остальные стражи читают `_facts`.
7. **Кодер (4.5) / тестер (8.9): `test_VIS19::test_vis166` — `_vis146_manifest_problems` больше не байт-равна
   коммиту спеки VIS-19, заменена token-проверкой.** Вынужденное следствие Т.3 (из функции убран sha-литерал →
   `_facts.tool_sha()`); условия сохранены (токены `cache_key, notebook_sha256, tool_sha256, tool_sha(),
   docker_image_id, requirements_sha256, VIS09F_NB_SHA, изменён`, запрет `732dc7b6`) + поведенческие детекторы
   VIS-146 живы. Приемлемо.
8. **Кодер (4.6): правка `test_VIS09e::_vis09d_guard_problems`** (страж констант `PILOT_DECK`/`DECK_SLIDES_TOTAL`
   в `test_VIS09d` теперь принимает литерал, равный `corpus()`, либо токен `__import__('_facts').corpus()[...]`).
   Не названа в §2.1 для `test_VIS09e`, но вынуждена Т.3.5 (константы `test_VIS09d` → `_facts.corpus()`); удаление
   строки или неверный литерал по-прежнему ловятся. Замечание: token-ветка чуть слабее литеральной проверки.
9. **Кодер (4.8) / тестер (8.12): CRLF→LF `test_ENV01.py`.** Сырой diff показывает весь файл; содержательный
   (`git diff --ignore-cr-at-eol`) — ровно +15/−21, только dedup и блок VIS-18. Шум диффа, семантики не меняет.
10. **Кодер (4.9) / тестер (8.13): нативные падения `test_VIS07`×6 и `test_VIS08a::vis95`** — `docker inspect`
    из дочернего процесса (`permission denied … dockerDesktopLinuxEngine`), среда; в Docker эти тесты SKIP
    (у кодера: 207 passed/19 skipped по фактовым файлам). К VIS-18 не относятся; по решению заказчика не перезапускались.
11. **Кодер (4.7): `PROTECTED_VIS09C_VARS = ()` + token-проверки `REPORT_TOTALS`/`report_totals`.** Не ослабление:
    литеральное сравнение утратило смысл после перевода на `_facts`, значение проверяется как факт
    (`_facts.report_totals() == manifest_totals(load_manifests()) == report()['totals']`, мутант totals ловится
    `vis13.report_totals_problems`), тела VIS-79/83 не менялись.
12. **Убраны дубли фактов VIS-20 из `test_VIS09f` (53/36, 127/85)** — прямо по Т.3.5; `test_VIS20` их держит
    (`CELLS`, ADR-токены), `test_VIS09f` сверяет `pilot_deck`/`pilot_reading` из `corpus()` с манифестом.

## Прогоны ревьюера (все — нативно, `.venv-tests`, `TEMP/TMP/TMPDIR=site_out/vis18/tmp`, `-p no:cacheprovider`)

| Команда | Результат | Время |
|---|---|---|
| `python -m pytest -q tests/test_VIS18.py -m "not slow and not aggregator"` | `24 passed` | 15.51 с (16 с) |
| `python -m pytest -q tests/test_VIS16.py -k "vis150_env01_allowlist_exact or vis150_detectors_allowlist_blocks or vis150_adr_pins_and_detectors"` | `3 passed, 10 deselected` | 1.96 с |
| `python -m pytest -q tests/test_VIS15.py -k "vis142_env01_allowlist"` | `1 passed, 13 deselected` | 1.07 с |
| `python -m pytest -q tests/test_VIS09e.py -k "inv_127_guards_not_weakened"` | `1 passed, 16 deselected` | 9.01 с |
| `python -m pytest -q tests/test_VIS09f.py -k "vis146_rebuild_only_manifests"` | `1 passed, 18 deselected` | 2.83 с |

Независимый скрипт (чтение `tests/allowlist_registry.py`, `tests/_facts.py`, `git show f4a19f6:tests/test_ENV01.py`)
— вывод приведён в таблице выше (454/454, 35 блоков, FROZEN 439 == дедуп, 6 баз `extension_problems == []`,
tool_sha/figure_sha/totals/fingerprint/adr/violation_limits/corpus, 64-hex в `_facts` нет).

Git-проверки: `git diff --name-status c53950a..1867032` (37 путей ⊆ §2.1 + учётные);
`git diff -U0 f4a19f6..1867032 -- <7 агрегаторов>` (по +1 строке); `git diff --ignore-cr-at-eol f4a19f6..1867032 -- tests/test_ENV01.py`
(+15/−21); `git diff --stat d9d7f07..HEAD -- tests/test_VIS135.py tests/test_VIS136.py` (оба отличаются);
`git diff --stat d9d7f07 3595b99 -- tests/test_VIS135.py tests/test_VIS136.py` (пусто).

**Не запускалось (по решению заказчика, лёгкий режим):** полный набор `pytest tests/ -q`, агрегаторы `-m aggregator`
(исполнение), Chrome/браузерные тесты, перевыгонка фигур, Docker-прогоны. Перечисленные выводы опираются на
логи кодера/тестера (честно указано в их отчётах) и на мои точечные прогоны выше.

## Что дальше

Кодер (круг 2): вернуть блок в `tests/test_VIS16.py::test_inv_vis150_env01_allowlist_exact` (текст выше),
обновить `reports/coder-VIS-18.md`, прогнать `tests/test_VIS16.py -k "vis150"` и `tests/test_VIS18.py`
(TEMP-правило), закоммитить `VIS-18: …`. Тестер — подтвердить прогонами круга 2. Ревьюер — сверить дифф круга 2
(ожидается только `tests/test_VIS16.py` + отчёты) и вынести PASS.

## Раунд 2 — вердикт: **PASS**

**Что сделано кодером (`4006e22`).** Коммит `4006e22` меняет ровно 2 файла:
`tests/test_VIS16.py` (+5/−0) и `reports/coder-VIS-18.md` (добавлен раздел «Круг 2 — FIX ревьюера»).
Дифф `1867032..4006e22` (3 файла) кроме них содержит только `reports/reviewer-VIS-18.md` — это мой отчёт
коммита `066851b`; иных путей в диапазоне нет, `git status` — только untracked `specs/VIS-17.md`.

**Возврат блока — дословно.** В `tests/test_VIS16.py::test_inv_vis150_env01_allowlist_exact` после
`assert aa is not None and vis15._env01_allowlist_problems(cur_src, aa) == []` (строка 1109) вставлены
5 строк (текущие строки 1110–1114), байт-в-байт равные `f4a19f6:tests/test_VIS16.py` строкам 1128–1132
(сверено Python: `HEAD[1109:1114] == f4a19f6[1127:1132]` → `True`): комментарий
`# VIS-19: test_VIS135/136 — ре-бейзлайн каскада …`, `for rel in ('tests/test_VIS135.py', 'tests/test_VIS136.py'):`,
`base = _git_bytes(BASE, rel)`, `assert base is not None and _sha_bytes(base) != _sha_bytes((ROOT / rel).read_bytes()), \`,
`f'{rel}: VIS-19 должен был его ре-бейзлайнить'`.

**Условия VIS-150 целы.** В теле функции на месте: `reg.registry_problems(cur_src) == []`,
`reg.block_problems(cur_src, 'VIS-16') == []`, `reg.extension_problems(cur_src, base) == []` по пяти базам
(`d9d7f07/7edd436/8ebcf37/aa858c0/1ab6539`), `vis15._env01_allowlist_problems(cur_src, aa) == []`, проверка README.
Других правок в тестах нет (+5 строк, из них 0 удалений).

**Прогоны раунда 2** (нативно, `.venv-tests`, `TEMP/TMP/TMPDIR=site_out/vis18/tmp`, `-p no:cacheprovider`):

| Команда | Результат | Время |
|---|---|---|
| `python -m pytest -q tests/test_VIS16.py -k "vis150"` | `3 passed, 10 deselected` | 2.06 с (2.6 с) |
| `python -m pytest -q tests/test_VIS18.py -m "not slow and not aggregator"` | `24 passed` | 16.11 с (16.6 с) |

Логи кодера (из отчёта и сообщения): нативно `test_VIS16 -k vis150` → 3 passed (2.14 с), `test_VIS18.py` →
24 passed (15.99 с); Docker `test_VIS16 -k vis150` → 3 passed (5.07 с); после коммита targeted → 3 passed.
Полный набор, агрегаторы (исполнение), Chrome, перевыгонка — не запускались (лёгкий режим).

**Итог.** Единственный пункт FIX круга 1 закрыт; VIS-155, VIS-156, VIS-157 подтверждены, VIS-158 подтверждён
полностью (VIS-158.4 больше не нарушен). Замечания круга 1 (временное исключение `specs/VIS-17.md` в VIS-148 —
снять после коммита VIS-17; слабая дизъюнкция в `test_vis156_facts_sources_are_clean`; упоминание
`BLOCK_COMMENTS` в README и пр.) остаются неблокирующими. **Вердикт раунда 2: PASS** — задача VIS-18 может
закрываться (форман: `docs/PROGRESS.md`, статус в `IMPROVEMENT-BACKLOG.md`, отдельный коммит).
