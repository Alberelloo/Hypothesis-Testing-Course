> **Отменено ADR 0061** (P1-06: презентационный слой удалён).

# VIS-18 · Удешевить контур проверок (allowlist-реестр, факты из источников, агрегаторы вне контура)

**Статус:** spec · **Дата:** 2026-12-21 · **Заказчик:** решение 2026-12-21 («проверяем только то, что делаем»; «почему тесты идут часами»;
«давай хуйнёй не страдаем») · **Ветка/база:** `autonomous-merged`, `f4a19f6` (VIS-20 закрыт) ·
**Задача:** `IMPROVEMENT-BACKLOG.md` § VIS-18 (строки 2315–2328) · **Трудоёмкость:** M (S–M по бэклогу;
фактически — M: 2 новых модуля, ~20 тест-файлов, без правок кода курса) · **Инварианты:** VIS-155…VIS-158
(номера свободны: `grep VIS-15[5-8]` находит только строки бэклога 2326–2328).
**Связанные документы:** `tests/README.md` (контуры), `docs/PIPELINE.md` (лёгкий контур), ADR не нужен:
содержание курса, алгоритмы и источники фактов не меняются, решение инфраструктурное и фиксируется
настоящей спекой + README/PIPELINE (ADR 0034/0047/0048 не трогаются).

## 1. Зачем

Каждая задача сейчас добавляет 4 строки в `ALLOWED_RX` (`tests/test_ENV01.py:444–1115`) и ломает
**live-стражи чужих задач**, которые пинят точное состояние списка относительно исторических баз
(`test_VIS09e::_env01_guard_problems`, `test_VIS15::_env01_allowlist_problems`, `test_VIS16::test_inv_vis150_env01_allowlist_exact`,
`test_VIS19::_env01_problems`, `test_VIS20::test_vis173_boundaries_and_not_weakened` inline, `test_VIS09f::test_inv_vis146_rebuild_only_manifests`
и детекторы): точные счётчики строк диффа (`+13/-0`, `+19/-0`, `+26`, `+32`, `(13,0)`, `(32,0)`), точные списки «добавленных
строк» и `count(...) == 1` по чужим блокам. Плюс sha/итоги/ревизии скопированы литералами в 10+ тестов
(`TOOL_SHA` — 3 файла, `C100_*`/`GEN026_*` — 3 файла, `REPORT_TOTALS` — 2, `VIOLATION_LIMITS` — 1, `READING_SLIDES`/`DECK_SLIDES_TOTAL`/`PILOT_DECK` — 5,
ревизии ADR — 7): любая перевыгонка фигур, правка инструмента, ADR или контента каскадом правит чужие тесты.
И наконец, целевой прогон задетых файлов идёт 18–20 мин, агрегаторы — ~57 мин, полный набор — ~3 ч (5304 теста).

Цель VIS-18 — чтобы **типовая задача** (новая спека/тест/отчёт; правка фигур/инструмента/ADR) не требовала
правки чужих стражей: allowlist пополняется одной записью в реестре, факты читаются из источников,
тяжёлые агрегаторы не попадают в быстрый/целевой контур, а контур по задаче зафиксирован в README и PIPELINE.
Содержание курса не меняется. Поведение стражей **не слабее**: лишняя/дубль/удалённая строка — красный,
подмена sha/итогов/ревизии — красный; прежние детекторы сохраняются.

## 2. Границы

### 2.1 Разрешённые пути (что можно менять)

| Путь | Что именно |
|---|---|
| `specs/VIS-18.md` | эта спека (архитектор) |
| `tests/allowlist_registry.py` | **новый** модуль: единый реестр белого списка и проверяющие функции (Т.1) |
| `tests/_facts.py` | **новый** модуль: факты из источников (Т.3) |
| `tests/test_ENV01.py` | только литерал `ALLOWED_RX`: дедупликация 21 повтора + блок VIS-18 (+15 строк); `test_ENV01E_*` не меняются |
| `tests/test_VIS09e.py` | `_env01_guard_problems` → обёртка над реестром; `test_inv_127_guards_not_weakened` — убрать исторические вызовы к живому списку; детекторы сохранить |
| `tests/test_VIS09f.py` | `_guard_problems` (обёртка работает без правки логики), `test_inv_vis146_rebuild_only_manifests` — снять счётчики ENV01 и литералы корпуса; `PROTECTED_VIS09C_VARS` |
| `tests/test_VIS09c.py` | только константы-факты (Т.3): `TOOL_SHA`, `C100_*`, `GEN026_*`, `REPORT_TOTALS`, `READING_SLIDES`, `PILOT_READING`, `PILOT_DECK`, `DECK_SLIDES_TOTAL` — присваивания из `_facts`; тела функций — байт-равны (кроме разрешённых ниже) |
| `tests/test_VIS09d.py` | только константы-факты слайдов из `_facts.corpus()` (Т.3) |
| `tests/test_VIS09b.py` | только `READING_SLIDES` из `_facts.corpus()` |
| `tests/test_VIS08a.py` | `TOOL_SHA` из `_facts`; литеральные `report['totals']`/`report['violations']` → сверка с источником (Т.3) |
| `tests/test_VIS16.py` | `VIS16_TOOL_SHA` из `_facts`; VIS-150 — generic-стражи; ADR-пины из `_facts`; `GUARD_ALLOWED` — при необходимости перечислить новые разрешённые узлы (только названные в спеке) |
| `tests/test_VIS15.py` | `_env01_allowlist_problems` → обёртка; `test_inv_vis142_env01_allowlist` — без точных счётчиков 26/32; детекторы сохранить |
| `tests/test_VIS19.py` | `_env01_problems`, `_pin_problems`, `_CASCADE_MARKERS`, `_adr47_problems`/`_adr34_problems`, `PILOT_DECK` — под новую схему; браузерные проверки не ослаблять |
| `tests/test_VIS20.py` | `_env01_vis20_problems` и live-блок test_vis173 (1114–1126) → реестр; `_adr_problems` — ревизии из `_facts`; `PILOT_DECK` оставить снимком VIS-20 |
| `tests/test_VIS135.py` | только live-вызовы `vis09e._env01_guard_problems` на снимке PRE_F2 (строки 1202–1216) → эквивалентные детекторы через реестр; замороженные `_env01_problems`/`_vis09e_rebaseline_problems`/`_vis09f_rebaseline_problems` НЕ менять |
| `tests/test_VIS136.py` | не менять (все его ENV01-проверки — по снимкам PRE_F2/BASE; live-вызовов нет) — только проверить в отчёте |
| `tests/test_VIS11.py`, `tests/test_VIS01.py`, `tests/test_VIS09a.py`, `tests/test_VIS09b.py` | только пины ревизий ADR → `_facts.adr_revision` (Т.3, 3г); прочие проверки не трогать |
| `tests/test_VIS13.py` | `REPORT_TOTALS`, `L02_STATIC_FIGURES`, `interact_sets == 2` → `_facts` (Т.3) |
| `tests/test_VIS07.py` | `VIOLATION_LIMITS` → `_facts.violation_limits()` (Т.3) |
| `tests/test_ENV58.py`, `tests/test_ENV29c.py` | `C100_SHA256`/`GEN026_SHA` → `_facts.figure_sha(...)` (Т.3) |
| `tests/test_VIS06.py`, `tests/test_VIZ_figures.py` | только если для Т.3 нужен экспорт/вызов (ожидается: не требуются) |
| `tests/conftest.py` | регистрация маркера `aggregator` в `pytest_configure` (Т.4) |
| `tests/test_B17a.py`, `test_B17b.py`, `test_B17site.py`, `test_B18.py`, `test_B30.py`, `test_B06a.py`, `test_Q07.py` | **только** строка `pytestmark = pytest.mark.aggregator` на уровне модуля; логика, тела тестов, марки `slow` не меняются |
| `tests/test_VIS18.py` | **новый** тест-страж VIS-155…VIS-158 + детекторы (Т.5) |
| `tests/README.md` | раздел «Контуры прогонов» + быстрая команда (Т.6) |
| `docs/PIPELINE.md` | раздел «Контуры проверок» (Т.6) |
| `reports/coder-VIS-18.md`, `reports/tester-VIS-18.md`, `reports/reviewer-VIS-18.md` | отчёты ролей |
| `reports/cycles/VIS-18-*.json` | артефакты `course_cycle` |

Учётные файлы (`IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md`) правит форман после PASS; они уже в белом списке.
Коммиты: сообщение начинается с `VIS-18:`; спека — отдельным коммитом архитектора (как в VIS-19/20).

### 2.2 Что НЕ входит

Содержание курса (ноутбуки, README занятий, данные), `figures/**` (в т.ч. манифесты/SVG — перевыгонка не нужна и не запускается),
`reports/viz-figures.json`, `env/**`, `design/**`, `site/**`, `course_viz/**`, `docs/decisions/**`
(ADR 0034/0047/0048 не трогать), `specs/VIS-19.md`, `specs/VIS-20.md`, `specs/VIS-17.md`, `CLAUDE.md`,
`.dsh/**`, `IMPROVEMENT-BACKLOG.md`/`docs/PROGRESS.md` (форман), `tests/requirements-tests.txt` (новых зависимостей нет —
только stdlib + pytest), `tests/exec_helpers.py`, `tests/test_AI_core_untouched.py`, `test_VIS09a/09b` (кроме пинов ревизий),
`test_VIS06.py`/`test_VIZ_figures.py` (если не понадобятся для Т.3), ядро занятий, Docker/перевыгонка, `site/build_site.py`
(в самой задаче не меняется; сборка сайта — только через фикстуру `built_site` в тестах).
НЕ делать: не удалять инварианты/детекторы «чтобы позеленеть», не ослаблять проверки, не менять пороги,
не создавать ADR, не переносить содержимое курса.

### 2.3 ALLOWED_RX: точные строки (Т.7)

Сейчас 460 записей, 439 уникальных (21 дубль, см. §3.1). VIS-18:
1) удаляет **21 строку-дубль** (позднее вхождение; комментарии сохраняются) → 439 уникальных;
2) добавляет **15 строк** блока `VIS-18` в конец списка:

```
r"^specs/VIS-18\.md$",
r"^tests/allowlist_registry\.py$",
r"^tests/_facts\.py$",
r"^tests/test_VIS18\.py$",
r"^reports/(coder|tester|reviewer)-VIS-18\.md$",
r"^reports/cycles/VIS-18-.*\.json$",
r"^docs/PIPELINE\.md$",
r"^tests/conftest\.py$",
r"^tests/test_B17a\.py$",
r"^tests/test_B17b\.py$",
r"^tests/test_B17site\.py$",
r"^tests/test_B18\.py$",
r"^tests/test_B30\.py$",
r"^tests/test_B06a\.py$",
r"^tests/test_Q07\.py$",
```

Итого после VIS-18: **454 записи** (439 исторических + 15), все уникальные. Все прочие файлы из §2.1 уже покрыты
существующими шаблонами (`^tests/test_ENV01\.py$`, `^tests/test_VIS09e\.py$`, … `^tests/test_VIS20\.py$`,
`^tests/test_VIS09c\.py$`, `^tests/test_VIS08a\.py$`, `^tests/test_VIS11\.py$`, `^tests/test_VIS01\.py$`,
`^tests/test_VIS09a\.py$`, `^tests/test_VIS09b\.py$`, `^tests/test_VIS13\.py$`, `^tests/test_VIS07\.py$`,
`^tests/test_ENV58\.py$`, `^tests/test_ENV29c\.py$`, `^tests/test_VIS09d\.py$`, `^tests/test_VIS06\.py$`,
`^tests/test_VIZ_figures\.py$`, `^tests/README\.md$`); универсального `^tests/[^/]+\.py$` в списке НЕТ.
`docs/PIPELINE.md`, `tests/conftest.py`, 7 агрегаторов, `tests/allowlist_registry.py`, `tests/_facts.py`,
`tests/test_VIS18.py`, `specs/VIS-18.md`, отчёты и циклы VIS-18 — не были покрыты и получают строки (15).

## 3. Факты разведки (проверено на `f4a19f6`; тяжёлые прогоны не запускались)

### 3.1 `ALLOWED_RX` (`tests/test_ENV01.py:444–1115`)

- Литерал списка: строки 444–1115 (672 строки: 460 regex-строк, 210 комментариев, `ALLOWED_RX = [` и `]`).
- Записей **460**, уникальных **439**, лишних **21** (дубли; первое вхождение — раньше): `^tests/test_ENV02c\.py$` (449, 488);
  `^docs/decisions/0036-.*\.md$` (495, 517); `^reports/.*ENV-11.*\.md$` (496, 512); `^tests/test_ENV11\.py$` (498, 511);
  `^reports/coder-ENV-44\.md$` (523, 739); `^reports/coder-ENV-47\.md$` (525, 751); `^tests/test_ENV44\.py$` (526, 738);
  `^tests/test_ENV45\.py$` (527, 592); `^tests/test_ENV46\.py$` (528, 743); `^tests/test_ENV47\.py$` (529, 750);
  `^docs/decisions/0040-.*\.md$` (532, 582); `^tests/test_ENV23\.py$` (533, 585); `^reports/.*ENV-23.*\.md$` (534, 586);
  `^tests/test_ENV17\.py$` (567, 655); `^tests/test_B07c\.py$` (570, 654); `^tests/test_V5\.py$` (571, 653);
  `^tests/test_ENV31\.py$` (601, 642); `^tests/test_ENV32\.py$` (602, 634); `^tests/test_ENV33\.py$` (603, 638);
  `^tests/test_ENV34a\.py$` (656, 665); `^tests/test_ENV41\.py$` (657, 711).
  Все дубли — в «ENV-префиксе» до строки 933; VIS-хвост (VIS-01…VIS-20, строки 933–1114) уникален и блочный.
  В хвосте один inline-комментарий у regex-строки — только строка 550 (ENV-13), тоже в префиксе.
- Исторические базы — множества ⊆ текущего (проверено `git show <rev>:tests/test_ENV01.py` + AST): `aa858c0` 442/421,
  `7edd436` 435/414, `8ebcf37` 431/410, `1ab6539` 447/426, `d9d7f07` 447/426, `f4a19f6` 460/439 (n/уникальных).
- Потребитель списка в самом ENV-01: `test_ENV01E_diff_within_whitelist` (1118–1123) — `re.match(rx, f)` для diff
  `_env_base()..HEAD`; дедупликация его не меняет.
- Все `_allowed_rx_list`-парсеры чужих тестов читают `ast.literal_eval` присваивания `ALLOWED_RX`
  (`test_VIS09e:1798`, `test_VIS09f:1976`, `test_VIS16:1075`, `test_VIS19`/`test_VIS20` — свои; `test_VIS15` — свой).
  Поэтому `ALLOWED_RX` остаётся **литеральным списком** (не вычислением).

### 3.2 Кто что пинит (live) и как теперь

| Файл : строка | Функция/тест | Что пинит сейчас | Как теперь |
|---|---|---|---|
| `tests/test_VIS09e.py:1871` | `_env01_guard_problems(cur, base, with_vis16=False, with_vis19=False, with_vis20=False)` | точные extras и `+13/-0`/`+19/-0` от `7edd436`/`8ebcf37`, `count==1` по блокам VIS-09e/09f/135/136/15/16/19/20 | обёртка `allowlist_registry.extension_problems(cur, base, blocks=…)`; сигнатура и kwargs-и сохраняются (вызовы `test_VIS09f`, `test_VIS16`, `test_VIS15` не меняются) |
| `tests/test_VIS09e.py:2033–2036` | `test_inv_127_guards_not_weakened` | `_line_diff_counts(pre_f2, live) == (13,0)`; вызов guard на снимке PRE_F2 | live-проверка `extension_problems(live, base7) == []`; снимок PRE_F2 → live убрать (историческая часть — снимковые стражи `test_VIS135/136`) |
| `tests/test_VIS09e.py:2056–2062` | детекторы guard | удаление строки VIS-09e, лишняя строка | сохранить (реестр ловит) |
| `tests/test_VIS09f.py:1998` | `_guard_problems(...)` | вызывает `vis09e._env01_guard_problems` на live + мутантах | не менять (обёртка ловит те же мутанты) |
| `tests/test_VIS09f.py:2316–2340` | `test_inv_vis146_rebuild_only_manifests` | `_line_diff_counts(pre_f2, live)==(13,0)`, `(8ebcf37, live)==(32,0)`, `rx.count(item)==1` по VIS-09f/16/19/20 | `registry_problems(live)==[]` + `block_problems(live,'VIS-09f')==[]`; литералы убрать |
| `tests/test_VIS09f.py:2307–2315,2310` | там же | 512/502, 22/16, 53/36, 127/85 | из `_facts.corpus()`/дубль фактов VIS-20 убрать (53/36 и 127/85 проверяет `test_VIS20`) |
| `tests/test_VIS15.py:595` | `_env01_allowlist_problems(cur, pre)` | `pre`-префикс, ровно блоки VIS-15+16+19+20, `+5/+4/+5/+4`, 26/32 | обёртка `extension_problems(cur, pre)`; `block_problems(cur,'VIS-15')` |
| `tests/test_VIS15.py:614–649` | `test_inv_vis142_env01_allowlist` | то же + 10 детекторов (удаление/дубль/лишняя/`ALLOWED_RX = [  # mutant`) | детекторы оставить; счётчики 26/32 убрать |
| `tests/test_VIS16.py:1090–1135` | `test_inv_vis150_env01_allowlist_exact` | точный хвост от `d9d7f07` = VIS16+VIS19+VIS20, `(13,0)`, 22/28/14, PRE_F2 13/19 | `registry_problems(live)==[]` + свой блок `block_problems(live,'VIS-16')`; вызовы guard на PRE_F2 (1123–1124) убрать |
| `tests/test_VIS16.py:1138–1169` | `test_inv_vis150_detectors_allowlist_blocks` | удаление/дубль/лишняя/комментарий в блоках VIS-16/19/20 через `vis09e._env01_guard_problems` | сохранить |
| `tests/test_VIS16.py:1177–1218` | `test_inv_vis150_adr_pins_and_detectors` | «ревизия 13»/«ревизия 8» литералами | ревизии из `_facts.adr_revision(47/34)`; мутанты — подмена в ADR-тексте |
| `tests/test_VIS19.py:2206–2224` | `_env01_problems(src)` | 9 шаблонов VIS-19/20 по 1 разу + диффы 18/26/32/13 от `aa858c0/7edd436/8ebcf37/1ab6539` | `registry_problems(src)` + `block_problems(src,'VIS-19')` |
| `tests/test_VIS19.py:2071–2105, 2229–2285` | `_pin_problems`, `_CASCADE_MARKERS` | токены `'== 26'`, `'== 32'`, `'ревизия 13'`, `'VIS19_ENV01_RX'`… | маркеры перевести на новую схему (`allowlist_registry`, `adr_revision(47)`…), перечислено в §4 Т.2/Т.3 |
| `tests/test_VIS19.py:2024–2054, 2075–2082` | `_adr47_problems`, `_adr34_problems`, `_pin_problems` | ревизии 13/8 литералами | из `_facts.adr_revision`; якоря — строка истории/строка VIS-22/перекрёстные ссылки ADR 0047/0048 |
| `tests/test_VIS20.py:1114–1126, 1191–1204` | `test_vis173…` inline + `_env01_vis20_problems(src)` | шаблоны VIS-20 по 1 разу, диффы 18/26/32/13, «лишняя строка после VIS-20» | `registry_problems(src)` + `block_problems(src,'VIS-20')`; 3 детектора сохранить |
| `tests/test_VIS20.py:1168–1188` | `_adr_problems` | ревизии 13/8 | из `_facts.adr_revision` |
| `tests/test_VIS135.py:1202–1216` | `test_inv_vis136_detector_allowlist_and_checks_removed` | вызовы `vis09e._env01_guard_problems` на снимке PRE_F2 | заменить на `registry_problems`/`extension_problems` по live-исходнику с теми же мутантами (удаление строк VIS-135/09e/09f, лишняя строка) |
| `tests/test_VIS135.py:749, 898, 972`; `tests/test_VIS136.py:754` | `_env01_problems`, `_vis09e_rebaseline_problems`, `_vis09f_rebaseline_problems` | счётчики **на снимках** PRE_F2/BASE | **не менять** (на новую задачу не реагируют) |
| `tests/test_VIS09c.py:80–85`; `test_VIS08a.py:52`; `test_VIS16.py:33` | `TOOL_SHA`, `VIS16_TOOL_SHA` | sha256 TOOL_FILES литералом | `_facts.tool_sha()` (пересчёт из `figures/build.py::TOOL_FILES` + sha файлов) |
| `tests/test_VIS09c.py:81–84`; `test_ENV58.py:86–87`; `test_ENV29c.py:47–49` | `C100_*`, `GEN026_*`, `C100_SHA256`, `GEN026_SHA` | sha256 SVG литералом | `_facts.figure_sha('l02','c100')`, `_facts.figure_sha('l16','gen026')` (манифест + сверка с файлами) |
| `tests/test_VIS09c.py:85`; `test_VIS13.py:56,57,414`; `test_VIS08a.py:745–755`; `test_VIS07.py:745–755` | `REPORT_TOTALS`, `L02_STATIC_FIGURES`, interact_sets, totals/violations, `VIOLATION_LIMITS` | итоги/нарушения/пределы литералами | `_facts.report_totals()`, `_facts.lesson_counts()`, `viz.manifest_totals(манифесты)`, `viz.ratchet_problems(отчёт, база)`, `_facts.violation_limits()` |
| `tests/test_VIS09b.py:80`; `test_VIS09c.py:73–76`; `test_VIS09d.py:52–54`; `test_VIS09e.py:85–87`; `test_VIS09f.py:76–78`; `test_VIS19.py:38` | `READING_SLIDES`, `DECK_SLIDES_TOTAL`, `PILOT_DECK`, `PILOT_READING` | числа корпуса литералами в 6 файлах | `_facts.corpus()` (пересчёт моделью `env/build.py::build_lesson_data` по 24 ноутбукам, кэш); литерал `PILOT_DECK` остаётся только в `test_VIS20.py:33` (снимок VIS-20) |
| `test_VIS01.py:699`; `test_VIS09a.py:271`; `test_VIS09b.py:1543,1580,1610–1619`; `test_VIS11.py:201,272,306–308,450–492`; `test_VIS19.py`; `test_VIS20.py` | пины VIS-22/25/73/84/85/86/87 | «ревизия 13»/«ревизия 8» в шапке/строках/списках | `_facts.adr_revision(47|34)`; проверки статуса/истории/строки VIS-22/перекрёстных ссылок сохранить |

### 3.3 Тяжёлые агрегаторы (Т.4)

Семь файлов запускают вложенные `pytest`-процессы (проверено grep по `tests/`): `test_B17a.py` (538: `B02/B04/B29 -m "not slow"`,
плюс 421 `test_B07c`), `test_B17b.py` (600: suite-parametrize, 506 `test_B07c`), `test_B17site.py` (352 `_pytest`; 2 slow-теста),
`test_B18.py`, `test_B30.py` (540: `B01`, `B14a -k inv_5`, …; 9 slow-тестов), `test_B06a.py` (432: `B01…B05 -m "not slow"`),
`test_Q07.py` (411: `REGRESSION` `B04/B06c/B16/B15a/B18/B12bank -m "not slow"`).
Сейчас у них нет общего маркера (только точечные `@pytest.mark.slow`: B17site — 2, B30 — 9, B06a — 1).
`pytest.ini`/`pyproject.toml`/`setup.cfg` в репозитории НЕТ; маркер `slow` регистрируется только в
`tests/conftest.py:11–15` (`pytest_configure`). Быстрая команда сейчас — `pytest tests/ -q -m "not slow"`
(`tests/README.md:13`, строка 195 — «Быстрый набор (`-m "not slow"`)»).
Мета-тесты (slow) сами запускают `-m "not slow"` по одиночным файлам-агрегаторам и ждут код 0:
`test_Q12.py:567–572` (`tests/test_B30.py -m "not slow"`), `test_B10/Q10.py:412–413`, `test_B13design.py:586–592`,
`test_B22.py:605–627` (поимённые node-id без `-m`), `test_Q13.py:672–692` (поимённо без `-m`), `test_Q30.py:43–51`.
**Следствие:** если пометить агрегаторы как `slow`, прогон `tests/test_B30.py -m "not slow"` вернёт код 5 («no tests ran»)
и сломает `test_Q12::test_inv_5_b30_not_slow_green` и др. Поэтому выбран вариант **только `aggregator`** (не `slow`):
быстрая команда становится `-m "not slow and not aggregator"`, полный набор `pytest tests/ -q` включает всё (slow и aggregator),
отдельный запуск — `-m aggregator`. Вложенные `-m "not slow"` в мета-тестах сохраняют прежнее поведение.

Время (источники, не перемерялось): агрегаторы ~57 мин, целевой блок 14 файлов ~18–20 мин, полный набор ~3 ч, 5304 теста
(`IMPROVEMENT-BACKLOG.md:2316–2318`); замеры отчётов: `reports/coder-B22.md:26` — 28 мин на `-m "not slow"` с агрегаторами;
`reports/coder-B14b.md:178` — 1460 passed за 5 мин 47 с; `reports/coder-B15a.md:29` — 20 мин; `reports/coder-Q02.md:72` —
23 мин 11 с (2134 passed); `reports/coder-Q08.md:52` — 31 мин 52 с (вложенные регрессии).

### 3.4 Источники фактов (Т.3)

- `figures/build.py:37–47` `TOOL_FILES` (9 файлов), `:120–129` `_env_hashes(lesson)` → `(nb_sha, req_sha, tool_sha)`;
  `tool_sha = sha256(конкатенация rel + '\0' + sha256(файл) + '\n')`; Docker не нужен. `:132` `_cache_key`, `:136` `_manifest_ok`.
- `reports/viz-figures.json`: `totals` = `{interact_frames_svg:400, interact_ref_svg:25, interact_sets:35, lessons_with_figures:23,
  static_figures:203, static_png_heavy:6, static_svg:197, svg_files:1244}`; `violations` = `{aspect_non_d3:{interact:375,static:146},
  duplicate_static_interact:9, foreign_color:{interact:42,static:40}, kegel:{interact:0,static:0}, missing_paragraph:0}`;
  `fingerprint = 863d7cf4…`; `lessons`: 23 slug × 16 ключей.
- Манифесты `figures/<slug>/manifest.json`: `tool_sha256 = 732dc7b6…1458` (сейчас), `notebook_sha256`/`cache_key`;
  `figures/l02/manifest.json` → `c100`: light `8d1c9348…6322`, dark `bac75f2b…1ef1`; `figures/l16/manifest.json` → `gen026`:
  light `e6af8187…0db8`, dark `b8e175fa…ff85`; sha файлов на диске совпадают с записями манифеста (проверено).
- Пересчёт итогов из манифестов уже есть: `tests/test_VIZ_figures.py:81–106` `manifest_totals`, `:130–132` `fingerprint_of`,
  `:596–628` `report_problems`, `:679–696` `ratchet_problems`.
- Пределы нарушений пилота: `tests/fixtures/viz-figures-pilot-baseline.json` `lessons.{l06,l07,l09}` (7 ключей:
  `foreign_color_figures, foreign_color_interact, aspect_non_d3, aspect_non_d3_interact, kegel_violations,
  duplicate_static_interact, missing_paragraph`) — совпадают с `VIOLATION_LIMITS` (`test_VIS07.py:745–755`);
  `reports/viz-figures.json` по этим slug равен базе (`vis67_counter_problems`).
- Ревизии ADR: `docs/decisions/0034-lecture-environment.md:3` — «ревизия 8»; `docs/decisions/0047-visual-language.md:3` — «ревизия 13»;
  независимые якоря: ADR 0047 строки 191, 386 упоминают «ADR 0034 D3.1 … ревизия 8»; ADR 0048 строка 136 — «Связь с ADR 0047 D8
  (ревизия 13) и ADR 0034 D3.1 (ревизия 8)» (строка 6 «связанных документов» содержит устаревшее «ревизия 7» — факт,
  VIS-18 её не правит; якорем не считать); история ревизий ADR 0047 (таблица, строка 13 = VIS-20),
  строка VIS-22 «принято (ревизия 13), D1–D8». ADR 0048 собственной ревизии не имеет (статус «принято 2026-12-21»).
- Числа корпуса слайдов: `env/build.py::build_lesson_data` → `data['slides']`, `data['deck']['slides']`; сборка печатает
  `env: lessons 24, slides <N>`; фикстура `built_site` (`tests/conftest.py:18–24`) даёт `<out>/env/manifest.json`
  (`lessons[*].slides`, `lessons[*].deck_slides`) и `env/data/<slug>.json`; `built_site` — session-scoped.
- Модуль `tests/_facts.py` не существует; `tests/allowlist_registry.py` не существует; `tests/test_VIS18.py` не существует.

### 3.5 Маркеры и конфиг

`tests/conftest.py` (24 строки): `pytest_configure` регистрирует `slow` (11–15), фикстура `built_site` (18–24).
Иных конфигов pytest нет. `pytest.mark.aggregator` сейчас не используется нигде (Counter маркеров: parametrize 382, slow 166,
skip 16, skipif 3, xfail 1).

## 4. Требуемый результат

### Т.1. Единый реестр белого списка — `tests/allowlist_registry.py` (новый)

1. **BLOCKS** — упорядоченная неизменяемая структура `tuple[tuple[str, tuple[str, ...]], ...]`:
   - историческая часть = дедуплицированный `ALLOWED_RX` коммита `f4a19f6` (439 строк, порядок первого вхождения);
     разбиение на именованные блоки — по существующим комментариям-заголовкам, начиная с `VIS-01`
     (VIS-01, VIS-09a, VIS-02, VIS-02b, VIS-05, VIS-06, VIS-03/04, VIS-07, VIS-09b, VIS-10, VIS-09c, VIS-11, VIS-12,
     VIS-08a, VIS-13, VIS-09d, VIS-14, VIS-08b, VIS-09e, VIS-09f, VIS-135, VIS-136, VIS-15, VIS-16, VIS-19, VIS-20 и т.д.
     — имена = ID задач; весь ENV-префикс до `VIS-01` — один блок `'ENV-base'`);
   - последний блок — `'VIS-18'` (15 строк §2.3).
   `flatten(BLOCKS)` == `ALLOWED_RX` по порядку и составу. Дубли в реестре запрещены; каждый блок непуст; имена уникальны.
   Константа `BASELINE_COMMIT = 'f4a19f6'` (для проверок).
2. Функции (все — чистые, без побочных эффектов; сообщения проблем на русском, с именем блока/шаблона):
   - `allowed_rx_of(src: str) -> list[str] | None` — AST: присваивание верхнего уровня `ALLOWED_RX = [...]` с литеральным
     списком; `None`, если присваивания нет или значение не литерал (`ast.literal_eval`).
   - `flatten(blocks=BLOCKS) -> list[str]`, `block_names(blocks=BLOCKS) -> tuple[str, ...]`,
     `block_rx(name, blocks=BLOCKS) -> tuple[str, ...]` (`KeyError`, если блока нет).
   - `registry_problems(src: str, blocks=BLOCKS) -> list[str]` — (а) литерал найден; (б) реестр валиден (уникальные имена,
     непустые блоки, нет дублей во flatten); (в) `allowed_rx_of(src) == flatten(blocks)` (порядок и состав; в проблеме —
     лишние/недостающие/переставленные); (г) формат исходника: строка присваивания ровно `ALLOWED_RX = [`, закрывающая `]`
     без хвоста; все строки литерала (кроме комментариев) — `    r"<rx>",` (допускается `\s+#…` только для единственной
     исторической строки-дубля `^tests/test_V13\.py$` с inline-комментарием в `'ENV-base'`); комментарии разрешены только
     **вне** тела блока (до первой regex-строки блока / между блоками); внутри блока — только regex-строки.
   - `extension_problems(src: str, base: str | None = None, blocks=BLOCKS) -> list[str]` — `registry_problems(src, blocks)`;
     если `base` задан: `base_list = allowed_rx_of(base)`; проблемы, если `base_list is None`, если
     `set(base_list) - set(flatten(blocks))` непусто («шаблоны базы не в реестре»), если `set(base_list) - set(cur)` непусто
     («удалены исторические шаблоны»). База может содержать дубли (они сравниваются множеством).
   - `block_problems(src: str, name: str, blocks=BLOCKS) -> list[str]` — `registry_problems` + блок `name` есть в реестре;
     каждый его шаблон встречается в `ALLOWED_RX` ровно 1 раз и присутствует по множеству.
3. `tests/test_ENV01.py`: `ALLOWED_RX` — литерал, равный `flatten(BLOCKS)` (дедуп + блок VIS-18, §2.3). Других правок нет.
4. Новая задача X добавляет: одну запись `('VIS-XX', (...))` в `BLOCKS` (в конец) и те же строки в конец `ALLOWED_RX`;
   тесты-стражи других задач не трогает. Свой блок X проверяет в `tests/test_<ID>.py` через `block_problems`/`registry_problems`.

### Т.2. Стражи без точных счётчиков

1. Все **live**-стражи из таблицы §3.2 переводятся на функции реестра (Т.1): обёртки сохраняют прежние имена и сигнатуры
   (в т.ч. `with_vis16/with_vis19/with_vis20` у `test_VIS09e._env01_guard_problems` — принимаются и игнорируются;
   допустим дополнительный `blocks=None`), чтобы `test_VIS09f::_guard_problems`, `test_VIS16`, `test_VIS15`, `test_VIS135`
   и внешние вызовы не ломались.
2. Удалить из live-стражей: точные счётчики строк диффа (`(13,0)`, `(19,0)`, `(26,0)`, `(32,0)`, `(18,0)`, `(8,0)`, `(22,0)`, `(28,0)`…),
   точные списки `expected_lines`/`expected_rx`, `cur_rx[:len(base_rx)] == base_rx`, `count(...)==1` по *чужим* блокам,
   вызовы guard на исторических снимках в live-тестах (`test_VIS16:1123–1124`, `test_VIS09e:2030,2033–2036`,
   `test_VIS135:1202–1216`).
3. Сохранить/перенести детекторы (мутанты в памяти от живого `tests/test_ENV01.py`):
   - удаление любой строки из блоков VIS-15/16/19/20/09e/09f/135 — красный;
   - дубль строки, лишняя строка (например `    r"^env/css/app\.css$",`), комментарий внутри блока,
     `ALLOWED_RX = [  # mutant` — красный;
   - собственный блок задачи (`VIS-15`, `VIS-16`, `VIS-19`, `VIS-20`, `VIS-09e`, `VIS-09f`) присутствует и равен
     `block_rx(...)`.
   Детекторы остаются в своих файлах (`test_VIS15`, `test_VIS16`, `test_VIS20`, `test_VIS09e`/`test_VIS09f`), плюс
   синтетические детекторы в `test_VIS18.py` (VIS-155, §6).
4. Снимковые стражи `test_VIS135.py:749,898,972` и `test_VIS136.py:754` (и их вызовы на `_git_text(PRE_F2|BASE)`)
   **не изменяются** — они не реагируют на новые задачи и служат историческим свидетелем; `test_VIS18` проверяет,
   что их тела байт-равны `f4a19f6`.
5. Обновить маркеры чужих тестов, которые зашиты на старые литералы (только перечисленное):
   `test_VIS19.py::_pin_problems` — для `test_VIS15.py` заменить `'== 26'`,`'== 32'` на `'allowlist_registry'`
   (и оставить `'VIS19_ENV01_RX'`, `'VIS20_ENV01_RX'`); `_CASCADE_MARKERS['tests/test_VIS15.py']` — так же заменить
   `'[0]) == 26'`,`'[0]) == 32'` на `'allowlist_registry'` (или `'extension_problems'`); для `test_VIS09e.py` оставить
   `'def _env01_guard_problems'`, `'with_vis19'`; для `test_VIS16.py` токены не меняются; для `test_VIS09f.py` —
   `'with_vis19'`/`'with_vis20'` остаются (вызовы с kwargs в детекторах `test_VIS15`/`test_VIS16` сохраняются).
6. `test_VIS16.py::GUARD_ALLOWED` и `_outside_lines`: в защищённых файлах (test_VIS09c/09e/09f/15/16/… ) **не добавлять
   новых импортов/узлов верхнего уровня**; там, где меняется константа-факт (var разрешён списком), присваивать её
   выражением `__import__('_facts').…` (без нового import-узла) либо локальным `import _facts` внутри разрешённой функции.
   Если всё же меняется разрешённая функция в protect-файле — убедиться, что её ключ есть в `GUARD_ALLOWED`
   (при необходимости добавить ровно изменённые ключи, не расширяя список «на всякий случай»).
   `test_VIS19.py::_pin_problems`/`_CASCADE_MARKERS` — обновить токены под новый вид (см. п. 5 и Т.3).

### Т.3. Факты из источников — `tests/_facts.py` (новый)

API (все — stdlib + `json`/`hashlib`/`importlib`; кэш `functools.lru_cache`; Docker не вызывается):
- `tool_sha() -> str` — sha256 по формуле `figures/build.py::_env_hashes` из `figures/build.py::TOOL_FILES`
  (можно вызвать `build._env_hashes(build._find_lesson('01'))[2]`); `tool_sha_of(rel_to_sha: dict[str,str]) -> str` —
  чистая формула (для детектора подмены); `TOOL_FILES` читается из `figures/build.py` (не копировать список).
- `figure_sha(slug, cell) -> {'light': hex, 'dark': hex}` — из `figures/<slug>/manifest.json` (запись `figures[*]`
  с `cell`); **проверяет**, что sha256 файлов `light`/`dark` на диске равны `light_sha256`/`dark_sha256`; при расхождении —
  `AssertionError` с сообщением (slug/cell/сторона).
- `manifest(slug) -> dict`, `report() -> dict` (`reports/viz-figures.json`),
  `report_totals() -> dict` — пересчёт из 24 манифестов (через `test_VIZ_figures.manifest_totals(load_manifests())` или
  эквивалент; не из `report()`), `report_fingerprint() -> str` — пересчёт `fingerprint_of`.
- `adr_revision(num: int|str) -> int` — из шапки `docs/decisions/<NNNN>-*.md` (ровно один файл):
  `adr_revision_of(text) -> int` — первое `ревизия\s+(\d+)` в первых 5 строках; `ValueError`, если нет.
- `lesson_counts(slug) -> {'static_figures': len(m['figures']), 'interact_sets': len(m.get('interact') or [])}` из манифеста.
- `violation_limits() -> dict` — `{slug: {7 ключей}}` для `l06/l07/l09` из `tests/fixtures/viz-figures-pilot-baseline.json['lessons']`.
- `corpus() -> dict` — пересчёт моделью сборки по 24 ноутбукам (без записи на диск): загрузить `env/build.py` (importlib),
  для каждого занятия `build_lesson_data(nb, SimpleNamespace(id=…, slug=…))`; вернуть
  `{'lessons': 24, 'reading_slides': Σ len(data['slides']), 'deck_slides_total': Σ len(data['deck']['slides']),
  'by_slug': {slug: {'reading':…, 'deck':…}}, 'pilot_deck': {'l02':…, 'l16':…}, 'pilot_reading': {'l02':…, 'l16':…}}`.
  Кэшируется (`lru_cache`); на текущем дереве даёт 512/502/22/16/30/18.

Потребители (заменить литералы; имена констант сохранить, чтобы не менять тела функций и детекторы):
1. `TOOL_SHA`/`VIS16_TOOL_SHA`: `test_VIS08a.py:52`, `test_VIS09c.py:80`, `test_VIS16.py:33` → `_facts.tool_sha()`.
2. `C100_LIGHT/DARK`, `GEN026_LIGHT/DARK` (`test_VIS09c.py:81–84`), `C100_SHA256` (`test_ENV58.py:86–87`),
   `GEN026_SHA` (`test_ENV29c.py:47–49`) → `_facts.figure_sha('l02','c100')` / `_facts.figure_sha('l16','gen026')`
   (словарь `{'light','dark'}`; `C100_SHA256`/`GEN026_SHA` — напрямую результат `figure_sha`).
3. `REPORT_TOTALS` (`test_VIS09c.py:85`, `test_VIS13.py:56`) → `_facts.report_totals()`; `L02_STATIC_FIGURES`
   (`test_VIS13.py:57`) и `interact_sets == 2` (`test_VIS13.py:414`) → `_facts.lesson_counts('l02')`;
   `test_VIS08a.py:745–748` (`report['totals'] == {...}`) → `== viz.manifest_totals(manifests)` (уже есть в 744;
   дубль убрать) и `report['violations']` — ключи + храповик (`viz.ratchet_problems`, строка 758) без литерала значений;
   `VIOLATION_LIMITS` (`test_VIS07.py:745–755`) → `_facts.violation_limits()`.
4. Ревизии ADR: `test_VIS01.py:699` — `f"ревизия {rev47}"` в шапке (rev47 = `_facts.adr_revision(47)`, локальный импорт);
   `test_VIS09a.py:271` (vis25_adr_problems) — то же; `test_VIS09b.py:1540–1588` (`_vis73_static_problems`) — требуемый
   токен не `'ревизия 13'`, а `'adr_revision(47)'` (и проверить, что `_facts.adr_revision(47)` совпадает с шапкой ADR,
   история/строка VIS-22 — прежние проверки строк 9–13 истории и VIS-22); `test_VIS11.py` vis84/vis85/vis86/vis87:
   `rev47 = _facts.adr_revision(47)`, `rev34 = _facts.adr_revision(34)`; шапки сверяются с `rev*`; строка истории `rev47`
   и строка VIS-22 `(ревизия {rev47})` обязательны; `VIS-87`: в `test_VIS01`/`test_VIS09a`/`test_VIS09b` нет старых
   литералов-пинов, есть вызов `adr_revision(47)`; `REBASE_REPLACEMENTS`/`_vis11_rebase_line` — цепочка по-прежнему
   включает финальную пару `('ревизия 12','ревизия 13')` (историческая замена), но проверка «текущий пин = ревизия ADR»
   идёт через `_facts`; `test_VIS16.py:1194–1218` — видимые пины и мутанты через `_facts.adr_revision`; `test_VIS19.py`
   `_adr47_problems`/`_adr34_problems`/`_pin_problems` и `test_VIS20.py::_adr_problems` — так же.
   Детекторы обязаны остаться красными: подмена номера в шапке ADR (первое вхождение `ревизия 13`→`12` / `ревизия 8`→`7`)
   ловится расхождением с историей/строкой VIS-22/перекрёстными ссылками ADR 0047/0048; подмена вызова `adr_revision(47)`
   на `adr_revision(34)` в пине — расхождением с шапкой.
   Отдельно: `test_VIS09f.py:265` `PROTECTED_VIS09C_VARS = ('REPORT_TOTALS',)` — тест 2502–2503 сравнивает литеральные
   значения у базы и live; заменить на пустой кортеж и проверку токена `'REPORT_TOTALS'` в `VIS-79` (строка 2497) +
   `'REPORT_TOTALS'`/`'report_totals'` в `test_VIS09c.py`. Другие `PROTECTED_VIS09C_FNS` не трогать.
5. Слайды/колода: `READING_SLIDES`, `DECK_SLIDES_TOTAL`, `PILOT_DECK`, `PILOT_READING` в `test_VIS09b.py:80`,
   `test_VIS09c.py:73–76`, `test_VIS09d.py:52–54`, `test_VIS09e.py:85–87`, `test_VIS09f.py:76–78` и `PILOT_DECK`
   в `test_VIS19.py:38` — присваивания из `_facts.corpus()` (имена сохраняются). Литерал `PILOT_DECK` в `test_VIS20.py:33`
   остаётся снимком VIS-20. Тела функций, использующих эти имена, не меняются (кроме `test_VIS09f.py:2307–2315`, см. Т.2).
   `test_VIS09f.py:2310–2315` (22/16, 53/36, 127/85) — заменить на сравнение с `_facts.corpus()` для deck-чисел;
   «53/36» и «127/85» — дубли фактов VIS-20 (`test_VIS20` их проверяет) — убрать из test_VIS09f.
6. Запрет застарелых литералов: `test_VIS18.py` сканирует перечисленные live-файлы на отсутствие старых литералов
   (`732dc7b6…1458`, `8d1c9348…6322`, `bac75f2b…1ef1`, `e6af8187…0db8`, `b8e175fa…ff85`, `'ревизия 13'`, `'ревизия 8'`
   в пин-функциях, `REPORT_TOTALS = {'static_figures': 203`, `VIOLATION_LIMITS = {`, `READING_SLIDES = 512` и т.п.).
   В `test_VIS18.py` сами старые значения допустимы только как константы-снимки для детекторов (с пометкой «снимок до VIS-18»).
7. Не трогать снимковые факты исторических задач (`C100`/`GEN026` в `test_VIS13`? — нет, они заменяются на `_facts`;
   `test_VIS20.PILOT_DECK`, `VIS09F_NB_SHA`, `VIS20_16_SOURCES`, `REN…`, литералы в `test_VIS15/135/136` по снимкам
   PRE_F2 и т.п. — остаются как есть).

### Т.4. Агрегаторы вне целевого контура

1. `tests/conftest.py::pytest_configure`: добавить регистрацию маркера
   `"aggregator: тяжёлый агрегатор — запускает вложенные pytest-прогоны; вне быстрого и целевого контура; запуск: pytest -m aggregator"`.
2. В семи файлах (`tests/test_B17a.py`, `test_B17b.py`, `test_B17site.py`, `test_B18.py`, `test_B30.py`, `test_B06a.py`,
   `test_Q07.py`) — **одна** новая строка уровня модуля после импортов: `pytestmark = pytest.mark.aggregator`
   (`import pytest` в каждом уже есть). Никаких других изменений; существующие `@pytest.mark.slow` не трогать.
3. Команды (закрепить в `tests/README.md` и `docs/PIPELINE.md`):
   - быстрый контур: `python -m pytest tests/ -q -m "not slow and not aggregator"` (заменяет `-m "not slow"` в README:13,195);
   - агрегаторы: `python -m pytest tests/ -q -m aggregator` (~57 мин; по команде/перед сдачей);
   - slow — по одному тесту/файлу; полный набор — `python -m pytest tests/ -q` (включает всё; ~3 ч; по команде/перед сдачей);
   - целевой контур задачи: свой тест + 2–4 задетых стража (по `-k`/node id).
4. `-m "not slow"` без `and not aggregator` больше НЕ считается быстрым контуром (включает агрегаторы); вложенные
   `-m "not slow"` в мета-тестах остаются рабочими и не меняются.

### Т.5. `tests/test_VIS18.py` (новый) — стражи и детекторы

Тесты с ID в имени (`test_vis155_*`, `test_vis156_*`, `test_vis157_*`, `test_vis158_*`), быстрые (без Chrome/Docker;
`built_site` — только где нужно; нативные прогоны — TEMP/TMP/TMPDIR=site_out/vis18/tmp). Содержание — §6.
Детекторы — мутанты в памяти (не менять файлы на диске): копии исходников/словарей; для `_facts.corpus`/`tool_sha`
допустимы monkeypatch/`tmp_path`-копии.

### Т.6. Документация контура

1. `tests/README.md`: новый раздел «## Контуры прогонов (VIS-18)» (после «Окружение»/«Уровни тестов»):
   целевой контур задачи (свой тест + 2–4 задетых стража), быстрый (`-m "not slow and not aggregator"`), агрегаторы
   (`-m aggregator`, список 7 файлов), slow (по одному), полный набор (по команде/перед сдачей, ~3 ч); правило
   «новая задача добавляет пути в `tests/allowlist_registry.py` (блок) и в `tests/test_ENV01.py` (строки) — чужие
   стражи не правятся»; правило «факты — через `tests/_facts.py`, литералы — только снимок исторической задачи»;
   «нативные прогоны с TEMP/TMP/TMPDIR=site_out/<task>/tmp (VIS-148: tempfile в корне при нерабочем %TEMP%)»;
   «ревьюер — чтение + точечные прогоны; полный набор — по команде/перед сдачей». Обновить команду в строке 13
   и формулировку «Быстрый набор» (строка ~195). Строку про вложенные прогоны (строка ~360) дополнить: вложенные
   `-m "not slow"` не фильтруют aggregator.
2. `docs/PIPELINE.md`: новый раздел «## Контуры проверок (VIS-18)»: те же контуры кратко + роли: кодер — свой тест
   и 2–4 задетых стража; тестер — тест на каждый инвариант + задетые стражи; ревьюер — чтение и точечные прогоны;
   полный набор/агрегаторы — только по команде формана или перед сдачей; в отчёте указывать, какие команды запущены
   (и время), TEMP/TMP/TMPDIR=site_out/<task>/tmp. В «Контроль со стороны формана» п. 5 — команда быстрого контура
   `-m "not slow and not aggregator"` (полный — отдельно, по команде).
3. История правок в `tests/README.md` — краткая запись VIS-18 (одна строка в конце списка истории).

### Т.7. ALLOWED_RX

См. §2.3: −21 дубль, +15 строк блока VIS-18 = 454 записи; `ALLOWED_RX == flatten(BLOCKS)`; порядок VIS-18 — последний.

## 5. Критерии приёмки

1. `tests/allowlist_registry.py` и `tests/_facts.py` существуют, API §4 реализован, дублей/литералов фактов нет.
2. `ALLOWED_RX` — литерал из 454 уникальных записей = `flatten(BLOCKS)`; блок VIS-18 — ровно 15 строк §2.3;
   `test_ENV01E_diff_within_whitelist` зелёный.
3. Все live-стражи §3.2 переведены на реестр; точные счётчики/диффы/чужие блоки из них удалены; обёртки сохраняют
   сигнатуры; снимковые стражи (`test_VIS135/136` frozen-функции) не изменены.
4. Литералы фактов (`TOOL_SHA`, `C100/GEN026`, `REPORT_TOTALS`, `VIOLATION_LIMITS`, `READING_SLIDES`/`DECK_SLIDES_TOTAL`/
   `PILOT_DECK`/`PILOT_READING`, ревизии ADR в пинах) заменены на `_facts`; `PILOT_DECK` в `test_VIS20` — снимок.
5. 7 агрегаторов помечены `pytestmark = pytest.mark.aggregator` (только маркер), маркер зарегистрирован в
   `tests/conftest.py`; быстрая команда в README/PIPELINE — `-m "not slow and not aggregator"`; полный набор их включает.
6. `tests/test_VIS18.py` покрывает VIS-155…VIS-158 и все детекторы §6; зелёный.
7. Прежние детекторы изменённых стражей зелёные (мутанты красные), сборка сайта зелёная (в тестах — через `built_site`;
   перед сдачей — `python site/build_site.py` форман), новые зависимости отсутствуют.
8. Содержание курса и замороженные области не тронуты (дифф VIS-18 ⊆ §2.1); `git status` — только разрешённые пути
   (+ untracked заказчика `research/`, `docs/design/voice-defense*` не трогать).
9. Отчёты `reports/coder-VIS-18.md`, `tester-VIS-18.md`, `reviewer-VIS-18.md` с логами лёгкого контура; полный набор —
   только если форман попросит (в отчёте честно указать, что не запускалось).

## 6. Инварианты VIS-155…VIS-158

Каждый инвариант — минимум один тест с ID в имени в `tests/test_VIS18.py`; детекторы — мутанты в памяти.

**VIS-155 (allowlist автонакопление).**
1. `registry_problems(live_src) == []`; `allowed_rx_of(live_src)` = 454 уникальные строки; `BLOCKS` валиден.
2. `FROZEN` (= исторические блоки) по множеству и порядку равен дедупликации `ALLOWED_RX` из `git show f4a19f6:tests/test_ENV01.py`
   (первое вхождение); все исторические базы (`aa858c0`, `7edd436`, `8ebcf37`, `1ab6539`, `d9d7f07`) ⊆ множества FROZEN.
3. Блок `VIS-18` = ровно 15 строк §2.3, последний, каждая по одному разу; собственные блоки VIS-09e/09f/15/16/19/20
   присутствуют в реестре и в `ALLOWED_RX` по одному разу (`block_problems`).
4. **Детектор «новая задача»:** синтетический блок `('VIS-99', (...))` добавлен в копию `BLOCKS` и его строки — в конец
   копии литерала `ALLOWED_RX` → `registry_problems(new_src, blocks=new_blocks) == []` и
   `extension_problems(new_src, base_src, blocks=new_blocks) == []` при базе `7edd436`/`8ebcf37`/`aa858c0`
   (т.е. новая задача проходит без правки старых стражей; проверяется также, что обёртки `test_VIS09e._env01_guard_problems`,
   `test_VIS15._env01_allowlist_problems` с `blocks=new_blocks` возвращают `[]`).
5. Детекторы (красные): лишняя строка вне реестра; дубль строки в литерале; удаление строки из блока VIS-18/VIS-20/VIS-15;
   строка не из реестра в блоке; комментарий внутри блока; `ALLOWED_RX = [  # mutant`; перестановка строк; `ALLOWED_RX`
   не литерал (вычисление) → `allowed_rx_of` вернул `None`/проблемы.
6. В `test_VIS15.py`/`test_VIS16.py`/`test_VIS19.py`/`test_VIS20.py`/`test_VIS09e.py` нет точных счётчиков диффа
   ENV01 и `count==1` по чужим блокам в live-функциях (проверка исходника по токенам: отсутствуют `(13, 0)`, `(19, 0)`,
   `(26, 0)`, `(32, 0)`, `== 26`, `== 32`, `expected_lines`, `expected_rx`, `expected_diff`; присутствуют обращения
   к `allowlist_registry`).

**VIS-156 (факты из источников).**
1. `tool_sha()` == независимому пересчёту по `figures/build.py::TOOL_FILES` и файлам == `tool_sha256` всех 24 манифестов;
   `tool_sha_of` при изменении sha любого файла даёт другое значение (детектор подмены).
2. `figure_sha('l02','c100')` / `figure_sha('l16','gen026')` == записям манифеста == sha256 файлов на диске;
   `_facts` не содержит hex-литералов 64 символов (AST/скан).
3. `report_totals()` == `manifest_totals(load_manifests())` == `reports/viz-figures.json['totals']`; `report_fingerprint()`
   == `fingerprint_of(...)` == `report()['fingerprint']`; `lesson_counts('l02')` == `{'static_figures': 18, 'interact_sets': 2}`
   (сверено с манифестом/report); `violation_limits()` == `pilot-baseline['lessons']` для l06/l07/l09 == текущему `VIOLATION_LIMITS`.
   Детекторы: подмена `report['totals']['static_figures']` / sha в копии манифеста / поля манифеста — красные
   (`test_VIS13`, `test_VIS09c`, `test_VIS07` детекторы зелёные; в `test_VIS18` — мутанты `_facts`-входов).
4. `adr_revision(47) == 13`, `adr_revision(34) == 8` (на текущем дереве), значение берётся из шапки ADR
   (`adr_revision_of` мутанта «ревизия 13»→«12» даёт 12); пины VIS-22/25/73/84/85/86/87 читают `_facts.adr_revision`,
   сверяются с историей ревизий (строка 13) и строкой VIS-22 `принято (ревизия {rev47}), D1–D8`, с перекрёстными
   ссылками ADR 0047/0048 на ADR 0034 «ревизия 8»; мутанты шапки ADR — красные в `vis85_problems`/`vis87_problems`/
   `_adr47_problems`/`_adr34_problems`.
5. `corpus()` даёт `reading_slides=512, deck_slides_total=502, pilot_deck={'l02':22,'l16':16}, pilot_reading={'l02':30,'l16':18}`
   на текущем дереве; константы `test_VIS09b/09c/09d/09e/09f` и `PILOT_DECK` test_VIS19 равны значениям `corpus()`
   (присваиванием, не литералом); `PILOT_DECK` в `test_VIS20.py` — литерал-снимок (не входит в запрет).
6. Скан исходников: в перечисленных live-файлах §4 Т.3 нет старых 64-hex литералов `732dc7b6…`, `8d1c9348…`, `bac75f2b…`,
   `e6af8187…`, `b8e175fa…`, нет `REPORT_TOTALS = {'static_figures': 203`, `VIOLATION_LIMITS = {`, `READING_SLIDES = 512`,
   `PILOT_DECK = {'l02': 22`, `'ревизия 13'`/`'ревизия 8'` в пин-функциях VIS-22/25/73/84/85/87; в `test_VIS20.py`
   `PILOT_DECK = {'l02': 22, 'l16': 16}` присутствует (снимок).
7. `_facts` не читает `reports/viz-figures.json` для `report_totals()`/`report_fingerprint()` (пересчёт из манифестов) —
   проверка исходника: в `report_totals`/`report_fingerprint` нет `report()`; детектор: изменение копии отчёта не меняет
   `report_totals()`; `report_problems`/`fingerprint_problems` на мутанте отчёта — красные (существующие детекторы).

**VIS-157 (агрегаторы не в целевом контуре).**
1. `AGGREGATOR_FILES` = 7 путей §3.3; каждый существует, у него модульный `pytestmark = pytest.mark.aggregator`
   (AST: Assign `pytestmark` → `pytest.mark.aggregator`); других изменений в них нет: `git diff f4a19f6 -- <файл>`
   показывает ровно одну добавленную строку `pytestmark = pytest.mark.aggregator` (допускается одна пустая строка вокруг).
2. Маркер `aggregator` зарегистрирован в `tests/conftest.py::pytest_configure` (строка `addinivalue_line` содержит `aggregator`).
3. Ни один другой `tests/test_*.py` не имеет модульного `pytestmark` с `aggregator` и декоратора `@pytest.mark.aggregator`.
4. `tests/README.md` и `docs/PIPELINE.md` содержат быструю команду `-m "not slow and not aggregator"`, команду
   `-m aggregator`, раздел про контуры (целевой/быстрый/агрегаторы/slow/полный) и правило `TEMP/TMP/TMPDIR=site_out/<task>/tmp`;
   в README нет быстрой команды `pytest tests/ -q -m "not slow"` без `and not aggregator`.
5. Детекторы: снятие `pytestmark` в копии файла → `aggregator_problems` непусто; `pytestmark = pytest.mark.slow` вместо
   `aggregator` → непусто; добавление `pytestmark` агрегатора чужому файлу → непусто; удаление регистрации маркера из
   conftest-копии → непусто.
6. Поведение pytest: `-m "not slow and not aggregator"` исключает все 7 файлов; `-m aggregator` выбирает только их;
   `pytest tests/ -q` (полный) их включает. Машинно: `test_VIS18` проверяет через `pytest --collect-only -q -m aggregator`
   (подпроцесс только collect, без запуска тестов; допустимо, если < ~60 с) ИЛИ статически — AST-марки + выражение
   маркеров; в отчёте тестера — фактический вывод collect по `-m aggregator` и по `-m "not slow and not aggregator"`
   (числа collected/deselected) хотя бы один раз.

**VIS-158 (границы и неослабление).**
1. Дифф коммитов `VIS-18:` (от коммита спеки) + рабочее дерево ⊆ путей §2.1 (в терминах `ALLOWED_RX` + учётные
   `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md`); обязательные пути в диффе: `specs/VIS-18.md`, `tests/allowlist_registry.py`,
   `tests/_facts.py`, `tests/test_VIS18.py`, `tests/test_ENV01.py`, `tests/conftest.py`, `tests/README.md`, `docs/PIPELINE.md`,
   7 агрегаторов; запрещённые (ноутбуки, `figures/`, `env/`, `design/`, `site/`, `course_viz/`, `docs/decisions/`) — не в диффе.
2. Замороженные снимковые стражи `test_VIS135.py::_env01_problems`, `_vis09e_rebaseline_problems`,
   `_vis09f_rebaseline_problems`, `test_VIS136.py::_env01_problems` (AST-тела) байт-равны `f4a19f6`.
3. Прежние детекторы живы и красные на мутантах: `test_VIS15::test_inv_vis142_env01_allowlist` (удаление/дубль/лишняя/
   comment-мутант), `test_VIS16::test_inv_vis150_detectors_allowlist_blocks`, `test_VIS20::test_vis173...` (3 мутанта),
   `test_VIS09e`/`test_VIS09f` детекторы ENV01, `test_VIS09c::test_inv_79_detector_changed_svg_or_tool_sha_caught`,
   `test_VIS13::test_vis106_detector_*`, `test_VIS07::test_inv_vis67_detector_stale_report_baseline_preview_caught`,
   `test_VIS09c::test_inv_vis77_detector_mutants_marked_draft_schema_caught`; список функций в `test_VIS18` (import + hasattr).
4. Ни один инвариант не удалён и не ослаблен: число тестов-функций в изменённых файлах не меньше, чем в `f4a19f6`
   (для каждого изменённого `tests/test_*.py` — `len(functions test_*) >= base`); ключевые `assert`-пороги (VIS-28 N×k,
   VIS-79 sha/байты, VIS-83 чтение=auto, VIS-123/124/125/126/130/132/133, VIS-100/101/102, VIS-84/85/86/87,
   VIS-67 храповик, VIS-143/147/148/149/150, VIS-159…173) не сняты — проверяется точечными прогонами задетых тестов
   (логи в отчёте тестера); полный набор — по команде.
5. `test_ENV01E_diff_within_whitelist` и `test_ENV01E_build_site_functions_unchanged` зелёные; сборка сайта rc 0
   (фикстура `built_site`; перед сдачей — `python site/build_site.py` форман).

## 7. Математическая корректность

Не применимо: формул, оценок и симуляций VIS-18 не меняет. Все числа спеки — счётчики файлов/строк/тестов, получены
разбором (AST/`git show`/JSON) и выводом кода; внешних источников нет. Правило stats-review «число — из вывода кода»
соблюдено: 460/439/21, 15, 454, 512/502/22/16/30/18, sha 732dc7b6…, 203/1244/35/23 — из кода/данных/git; временные
цифры — из бэклога (решение заказчика 2026-12-21) и отчётов (`reports/coder-B22.md:26` и др.), с указанием источника.

## 8. План изменений и лёгкий контур

**Роли:** архитектор — эта спека (готово); кодер (flash, ветка `autonomous-merged`) — Т.1–Т.7, коммит `VIS-18: …`,
отчёт `reports/coder-VIS-18.md`; тестер (flash) — тесты VIS-155…158 в `tests/test_VIS18.py` + прогоны, отчёт
`reports/tester-VIS-18.md`; ревьюер (pro) — чтение диффа + точечные прогоны, `reports/reviewer-VIS-18.md` PASS/FAIL.
Chrome/Docker не нужны; сборка сайта — через `built_site` (и `python site/build_site.py` в конце — форман).

**Порядок кодера:** (1) `tests/allowlist_registry.py` + дедуп/блок VIS-18 в `test_ENV01.py`; (2) `tests/_facts.py`;
(3) обёртки/стражи Т.2; (4) константы-факты Т.3; (5) маркер агрегаторов Т.4; (6) README/PIPELINE Т.6;
(7) `tests/test_VIS18.py`; (8) лёгкий контур, отчёт.

**Лёгкий контур (обязательный минимум для кодера/тестера/ревьюера; НЕ полный набор, НЕ агрегаторы):**

PowerShell (нативные прогоны — с изолированным TEMP, VIS-148):
```powershell
$t = "$PWD\site_out\vis18\tmp"; New-Item -ItemType Directory -Force $t | Out-Null
$env:TEMP = $t; $env:TMP = $t; $env:TMPDIR = $t
.venv-tests\Scripts\python.exe -m pytest -q tests/test_VIS18.py
.venv-tests\Scripts\python.exe -m pytest -q tests/test_ENV01.py -k "ENV01E"
.venv-tests\Scripts\python.exe -m pytest -q tests/test_VIS15.py -k "vis142_env01_allowlist"
.venv-tests\Scripts\python.exe -m pytest -q tests/test_VIS16.py -k "vis150_env01_allowlist_exact"
.venv-tests\Scripts\python.exe -m pytest -q tests/test_VIS09e.py -k "inv_127_guards_not_weakened"
.venv-tests\Scripts\python.exe -m pytest -q tests/test_VIS09f.py -k "vis134_guards_not_weakened_and_detectors or vis146_rebuild_only_manifests"
.venv-tests\Scripts\python.exe -m pytest -q tests/test_VIS19.py -k "vis166_adr_and_pins_and_boundaries"
.venv-tests\Scripts\python.exe -m pytest -q tests/test_VIS20.py -k "vis173_boundaries_and_not_weakened"
```
И точечно задетые фактами (после Т.3): `tests/test_VIS09c.py -k "vis79 or vis77"`, `tests/test_VIS08a.py -k "vis95 or vis96"`,
`tests/test_VIS07.py -k "vis67"`, `tests/test_VIS13.py -k "vis106"`, `tests/test_ENV58.py`, `tests/test_ENV29c.py`,
`tests/test_VIS11.py -k "vis84 or vis85 or vis87"`, `tests/test_VIS01.py -k "vis22"`, `tests/test_VIS09a.py -k "vis25"`,
`tests/test_VIS09b.py -k "vis73"`, `tests/test_VIS09d.py -k "vis103 or vis101"`, `tests/test_VIS135.py -k "vis136"`.
Быстрый контур целиком (`-m "not slow and not aggregator"`) и полный набор — только по команде формана/перед сдачей;
если запускались — записать команду, число passed/deselected и время в отчёт. Ревьюер: чтение диффа + 2–4 точечных
прогона (test_VIS18 и любые задетые стражи).

## 9. Риски и меры

1. **Ослабление allowlist-стражей.** Мера: реестр — источник истины, live-стражи = `registry_problems` + `extension_problems`
   (префикс базы по множеству, запрет удаления, запрет лишних, формат блока, запрет дублей) + собственный блок задачи;
   детекторы §6 VIS-155/158 сохранены; история (`f4a19f6`) закреплена в `test_VIS18`; `FROZEN` нельзя править без красного.
2. **Дубли в историческом списке.** 21 дубль удаляется в VIS-18 (множество покрытия не меняется: 439 уникальных).
   Детекторы, удалявшие «свою» строку, найдут её (все задачи-блоки уникальны и остаются); проверить `git diff` списка:
   удалены только строки-дубли, добавлены только 15 строк VIS-18.
3. **Совместимость вызовов.** `test_VIS09f::_guard_problems`, `test_VIS135`, `test_VIS16` вызывают
   `vis09e._env01_guard_problems` с kwargs — обёртка сохраняет сигнатуру (лишние kwargs игнорируются) и возвращает список
   проблем; обёртки в `test_VIS15`/`test_VIS19`/`test_VIS20` сохраняют имена. Снимковые вызовы PRE_F2 заменяются на
   live-эквиваленты только там, где перечислено (§3.2), frozen-функции не трогаются.
4. **`_outside_lines`/GUARD_ALLOWED (test_VIS16).** В защищённых файлах новые импорты/узлы верхнего уровня запрещены —
   константы-факты присваивать через `__import__('_facts')` или локальный импорт в разрешённой функции; новые разрешённые
   узлы перечислять в `GUARD_ALLOWED` точечно (только изменённые), не расширяя список.
5. **`PROTECTED_VIS09C_FNS/VARS` (test_VIS09f).** Тела защищённых функций не менять (константы подставляются через
   имена); для `REPORT_TOTALS` снять литеральное сравнение и заменить token-проверкой. Это не ослабляет VIS-79/83:
   их проверки по токенам/фактам остаются (см. 2494–2508).
6. **Маркер `slow` vs `aggregator`.** Если пометить 7 файлов `slow`, сломаются мета-тесты, ждущие код 0 от
   `pytest <агрегатор> -m "not slow"` (exit 5). Мера: только `aggregator`; быстрая команда — `-m "not slow and not aggregator"`;
   полный набор не меняется. Проверить, что модульный `pytestmark` не конфликтует с точечными `slow`-марками
   (B17site/B30/B06a) и с node-id-запусками без `-m` (B22/Q13) — они не фильтруются.
7. **`_facts.corpus()` по 24 ноутбукам.** Модель сборки без исполнения ячеек; время — как
   `test_inv_vis83_corpus_reading_independent_of_labels` (один проход по 24 ноутбукам); кэш `lru_cache`, чтобы импорт
   5 файлов не считал 5 раз. Если сборка модели падает на каком-то занятии — тот же `BuildError`, что у `env/build.py`
   (не глотать).
8. **Недоделанные пины контента.** Живые снимки-литералы прошлых задач вне списка (например, `layouts 194/38/266/4` в
   `test_VIS16.py:529`, `53/36`, `127/85` в `test_VIS20`, `VIS09F_NB_SHA`, `VIS20_16_SOURCES`, `SHRUNK_OK`,
   `EXPECTED_TITLES` и др.) VIS-18 не трогает: это снимки исторических задач; их каскад при будущих контентных задачах —
   остаточный долг (кандидат в VIS-19+), в VIS-18 не входит.
9. **Единственный прогон.** По решению заказчика полный набор в VIS-18 не гоняется; риск неизвестной регрессии в
   нетронутых местах снижается тем, что изменённые файлы проверяются точечно, frozen-снимки не меняются, а дифф путей
   ограничен §2.1. В отчётах честно указать, что запускалось.

## 10. Что НЕ делается

- Не меняются содержание, ноутбуки, фигуры, манифесты, `reports/viz-figures.json`, `env/`, `design/`, `site/`,
  `course_viz/`, ADR, бэклог/PROGRESS (форман), `tests/exec_helpers.py`, `test_AI_core_untouched.py`.
- Не перевыгоняются фигуры, не запускаются Docker-тесты и Chrome; не устанавливаются пакеты.
- Не удаляются/не ослабляются инварианты и детекторы; не расширяются белые списки сверх §2.3; не вводится
  универсальный шаблон `^tests/...` или `^.*` (allowlist остаётся пофайловым).
- Не переводятся на источники пины-снимки исторических задач вне §4 Т.3 (см. риск 8); не меняется логика 7 агрегаторов.
- Не делается VIS-17/VIS-19/VIS-20-контент и прочие задачи бэклога.

## 11. Документация

- `tests/README.md`: раздел «Контуры прогонов (VIS-18)» + обновлённые команды + правило добавления путей и фактов +
  запись истории правок VIS-18.
- `docs/PIPELINE.md`: раздел «Контуры проверок (VIS-18)» + команда быстрого контура в контроле формана.
- Отчёты ролей: `reports/coder-VIS-18.md` (что сделано, файлы, лёгкий контур с логами), `reports/tester-VIS-18.md`
  (каждый инвариант VIS-155…158: код теста + лог), `reports/reviewer-VIS-18.md` (PASS/FAIL с обоснованием).
- `test_VIS18.py` — самодокументируемые докстринги инвариантов VIS-155…158.
