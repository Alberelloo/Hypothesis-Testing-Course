# Кодер VIS-18 — удешевить контур проверок (реестр allowlist, `_facts`, агрегаторы вне контура, лёгкий контур)

**Задача:** VIS-18 (`specs/VIS-18.md`), ветка `autonomous-merged`. **Коммиты:** `79ae154` (реализация), `e7daf2a` (отчёт), круг 2 — возврат блока VIS-150 по FIX ревьюера.
**Лёгкий контур** (решение заказчика): полный набор и агрегаторы не запускались; Chrome/Docker-браузер не использовались.

## Круг 2 — FIX ревьюера (вердикт `reports/reviewer-VIS-18.md`, коммит `066851b`)

- `tests/test_VIS16.py::test_inv_vis150_env01_allowlist_exact`: **возвращён блок «VIS-135/136 ≠ d9d7f07»**
  (база `f4a19f6`, строки 1128–1132) после `assert aa is not None and vis15._env01_allowlist_problems(cur_src, aa) == []`
  и перед проверкой README — байт-в-байт из базы:
  ```python
      # VIS-19: test_VIS135/136 — ре-бейзлайн каскада (разрешённые узлы — GUARD_ALLOWED; проверка в test_inv_vis148)
      for rel in ('tests/test_VIS135.py', 'tests/test_VIS136.py'):
          base = _git_bytes(BASE, rel)
          assert base is not None and _sha_bytes(base) != _sha_bytes((ROOT / rel).read_bytes()), \
              f'{rel}: VIS-19 должен был его ре-бейзлайн'
  ```
  При переводе VIS-150 на реестр этот assert-блок был снят по ошибке (не входил в перечень снимаемых счётчиков
  §4 Т.2.2 спеки); условия `registry_problems(cur_src) == []` и `block_problems(cur_src, 'VIS-16') == []` сохранены.
  Блок проходит на текущем дереве: `tests/test_VIS135.py` и `tests/test_VIS136.py` отличаются от `d9d7f07`.
- Прогоны круга 2 (логи `site_out/vis18/tmp/vis18-round2-*.log`, нативно — TEMP/TMP/TMPDIR=`site_out/vis18/tmp`):
  - `tests/test_VIS16.py -k "vis150"` → `3 passed, 10 deselected in 2.14s` rc=0
  - `tests/test_VIS18.py -m "not slow and not aggregator"` → `24 passed in 15.99s` rc=0
  - Docker `tests/test_VIS16.py -m "not slow and not aggregator" -k "vis150"` → `3 passed, 10 deselected in 5.07s` rc=0
  - в корне нет `tmp*`; `git status` — только untracked `specs/VIS-17.md` (параллельная спека, не включалась).

## Что сделано (Т.1–Т.6)

- **Т.1** Новый `tests/allowlist_registry.py`: `BASELINE_COMMIT = 'f4a19f6'`, `BLOCKS` — кортеж `(name, tuple[rx])`
  (35 блоков: 34 исторических + последний `VIS-18`), `BLOCK_COMMENTS` (канонические заголовки), `FROZEN` (все блоки
  кроме `VIS-18`), функции `allowed_rx_of`, `flatten`, `block_names`, `block_rx`, `registry_problems`,
  `extension_problems`, `block_problems` (русские сообщения с именем блока/шаблона).
  `tests/test_ENV01.py`: удалены 21 строка-дубль (позднее вхождение, комментарии сохранены), в конец дописаны 14
  оставшихся строк блока VIS-18 (строка `^specs/VIS-18\.md$` уже была в коммите спеки) → **454 записи, все уникальные**;
  `ALLOWED_RX == flatten(BLOCKS)` по порядку. `test_ENV01E_*` не менялись.
- **Т.2** Live-стражи allowlist переведены на реестр: `test_VIS09e::_env01_guard_problems` (обёртка
  `extension_problems`, сигнатура и `with_vis16/with_vis19/with_vis20` сохранены, добавлен `blocks=None`),
  `test_VIS09e::test_inv_127_guards_not_weakened` (сняты `_line_diff_counts(pre_f2, live)==(13,0)` и вызов на снимке),
  `test_VIS09f::test_inv_vis146_rebuild_only_manifests` (реестр + `block_problems('VIS-09f')`, счётчики и чужие блоки
  убраны, 53/36 и 127/85 — дубли VIS-20 — убраны), `test_VIS15::_env01_allowlist_problems` (обёртка
  `extension_problems` + `block_problems('VIS-15')`, `blocks=None`) и `test_inv_vis142_env01_allowlist` (счётчики
  22/26/28/32/18 сняты, 10 детекторов сохранены), `test_VIS16::test_inv_vis150_env01_allowlist_exact` (реестр +
  свой блок; вызовы guard на PRE_F2 и счётчики убраны) и `test_inv_vis150_adr_pins_and_detectors` (ревизии из
  `_facts`), `test_VIS19::_env01_problems` (= `block_problems('VIS-19')`), `_pin_problems`, `_CASCADE_MARKERS`,
  `_adr47_problems`, `_adr34_problems`, `test_VIS20::_env01_vis20_problems` (= `block_problems('VIS-20')`),
  live-блок ENV01 в `test_vis173`, `_adr_problems`, `test_VIS135::test_inv_vis136_detector_allowlist_and_checks_removed`
  (вызовы guard на снимке PRE_F2 заменены на `registry_problems`/`extension_problems` по живому `test_ENV01.py`
  с теми же мутантами). Замороженные снимковые `test_VIS135.py:749,898,972` и `test_VIS136.py:754` не менялись
  (проверено AST/байт-равенством в `test_VIS18`).
- **Т.3** Новый `tests/_facts.py` (200 строк, stdlib): `tool_sha`, `tool_sha_of`, `figure_sha` (сверяет файлы на
  диске), `manifest`, `report`, `report_totals`, `report_fingerprint` (пересчёт по 24 манифестам, не из отчёта),
  `adr_revision`/`adr_revision_of`, `lesson_counts`, `violation_limits`, `corpus` (`lru_cache`, модель
  `env/build.py::build_lesson_data`, 0.6 с). Литералы заменены: `TOOL_SHA` (VIS08a, VIS09c), `VIS16_TOOL_SHA`,
  `C100_*`/`GEN026_*` (VIS09c), `C100_SHA256` (ENV58), `GEN026_SHA` (ENV29c), `REPORT_TOTALS` (VIS09c, VIS13),
  `L02_STATIC_FIGURES`, `interact_sets == 2` (VIS13), `report['totals']`/`violations` (VIS08a → `_facts.report_totals()`
  + ключи + храповик), `VIOLATION_LIMITS` (VIS07), `READING_SLIDES`/`DECK_SLIDES_TOTAL`/`PILOT_DECK`/`PILOT_READING`
  (VIS09b/09c/09d/09e/09f, PILOT_DECK в test_VIS19) → `_facts.corpus()`, ревизии ADR (VIS01, VIS09a, VIS09b, VIS11,
  VIS16, VIS19, VIS20) → `_facts.adr_revision(47|34)`, `test_VIS09f._vis146_manifest_problems` → `_facts.tool_sha()`.
  `PROTECTED_VIS09C_VARS = ()` + token-проверки `REPORT_TOTALS`/`report_totals`.
  В защищённых GUARD_ALLOWED файлах новые верхнеуровневые импорты не добавлялись: `__import__('_facts')…` в
  присваиваниях разрешённых `var:` / локальные импорты в разрешённых функциях; в `GUARD_ALLOWED` добавлен только
  `var:REPORT_TOTALS` для `tests/test_VIS09c.py`.
- **Т.4** 7 агрегаторов (`test_B17a/B17b/B17site/B18/B30/B06a/Q07`) — ровно `+1` строка `pytestmark = pytest.mark.aggregator`
  (diff от `f4a19f6`: +1/−0 у каждого, логика/`slow` не менялись); маркер зарегистрирован в
  `tests/conftest.py::pytest_configure`.
- **Т.5** Новый `tests/test_VIS18.py` (24 теста): VIS-155 (6 тестов, вкл. синтетический блок VIS-99 и 9 детекторов),
  VIS-156 (8 тестов, вкл. мутанты манифеста/отчёта/шапок ADR и исполнение мутанта пина VIS-22 с `adr_revision(34)`),
  VIS-157 (5 тестов: AST-маркер, diff +1 строка, регистрация, чужие файлы, docs, детекторы, `pytest --collect-only`
  по одному агрегатору), VIS-158 (5 тестов: дифф ⊆ §2.1 и обязательные пути, frozen-снимки, живые детекторы,
  число test-функций ≥ базы, ENV01E + `built_site`). Без `slides <число>`, без тяжёлых вложенных subprocess.
- **Т.6** `tests/README.md`: раздел «## Контуры прогонов (VIS-18)» (таблица контуров, 7 агрегаторов, правила
  allowlist/_facts/TEMP/ревьюер), быстрая команда `-m "not slow and not aggregator"` (строка 13 и «Быстрый набор»),
  дополнение про вложенные `-m "not slow"`, запись истории VIS-18. `docs/PIPELINE.md`: раздел «## Контуры проверок
  (VIS-18)», п. 5 контроля формана — быстрая команда.

## Файлы (коммит `79ae154`, `+/−`)

| Файл | + | − |
|---|---|---|
| `tests/allowlist_registry.py` (новый) | 926 | 0 |
| `tests/_facts.py` (новый) | 200 | 0 |
| `tests/test_VIS18.py` (новый) | 816 | 0 |
| `tests/test_ENV01.py` | 1218 | 1225 |
| `tests/conftest.py` | 4 | 0 |
| `tests/README.md` | 23 | 4 |
| `docs/PIPELINE.md` | 10 | 1 |
| `tests/test_B17a.py`, `test_B17b.py`, `test_B17site.py`, `test_B18.py`, `test_B30.py`, `test_B06a.py`, `test_Q07.py` | по 1 | 0 |
| `tests/test_VIS09e.py` / `test_VIS09f.py` | 30 / 22 | 147 / 37 |
| `tests/test_VIS15.py` / `test_VIS16.py` | 13 / 48 | 27 / 65 |
| `tests/test_VIS19.py` / `test_VIS20.py` | 47 / 43 | 45 / 45 |
| `tests/test_VIS135.py` | 16 | 11 |
| `tests/test_VIS09b.py` / `09c.py` / `09d.py` | 20 / 10 / 3 | 3 / 10 / 3 |
| `tests/test_VIS08a.py` / `test_VIS07.py` / `test_VIS13.py` | 6 / 1 / 4 | 12 / 11 / 3 |
| `tests/test_VIS11.py` / `test_VIS01.py` / `test_VIS09a.py` | 53 / 2 / 5 | 42 / 2 / 3 |
| `tests/test_ENV58.py` / `test_ENV29c.py` | 1 / 1 | 2 / 4 |

## Факты (из кода/прогонов)

- `ALLOWED_RX`: было 461 запись / 440 уникальных (f4a19f6: 460/439 + строка спеки VIS-18); удалено 21 дубль-строка,
  дописано 14 → **454 записи, 454 уникальные**; покрытие по множеству сохранено (set(HEAD) ⊆ set(new)).
- `BLOCKS`: 35 блоков; `FROZEN` = 439 шаблонов == дедупликация `ALLOWED_RX` f4a19f6 (порядок первого вхождения);
  блок `VIS-18` — 15 строк §2.3, последний; свои блоки VIS-09e (4), VIS-09f (4), VIS-15 (5), VIS-16 (4), VIS-19 (5),
  VIS-20 (4) — `block_problems == []`.
- `extension_problems(live, base) == []` для баз `f4a19f6`, `aa858c0`, `7edd436`, `8ebcf37`, `1ab6539`, `d9d7f07`.
- `_facts`: `tool_sha() = 732dc7b6…1458` (== 24 манифеста), `figure_sha('l02','c100')`, `figure_sha('l16','gen026')`
  совпадают с манифестами и файлами, `report_totals()` == отчёт (203/35/23/1244 + …), `report_fingerprint()`
  == `863d7cf4…`, `lesson_counts('l02') == {'static_figures': 18, 'interact_sets': 2}`,
  `adr_revision(47) == 13`, `adr_revision(34) == 8`, `corpus()` = lessons 24, reading 512, deck 502,
  pilot_deck `{'l02': 22, 'l16': 16}`, pilot_reading `{'l02': 30, 'l16': 18}`.
- `collect`: `tests/ --collect-only -q -m "not slow and not aggregator"` → `5260/5717 tests collected (457 deselected) in 27.44s`;
  `-m aggregator` → `290/5717 tests collected (5427 deselected) in 27.09s`. Всего 5717 тестов.
- Число test-функций в каждом изменённом `tests/test_*.py` не меньше `f4a19f6` (равно во всех: 25/17/19/25/12/35/26/13/11/16/8/8/9/28/10/15/26/13/10).

## Прогоны (логи — `site_out/vis18/tmp/vis18-*.log`; нативно — TEMP/TMP/TMPDIR=`site_out/vis18/tmp`)

### Docker (course-tests:latest), лёгкий контур

```
tests/test_VIS18.py -q -m "not slow and not aggregator" -p no:cacheprovider -rfEs
24 passed in 154.42s (0:02:34)                                  rc=0

tests/test_ENV01.py -q -m "not slow" -k "ENV01E or ENV01" -p no:cacheprovider -rfEs
25 passed in 88.01s (0:01:28)                                   rc=0

tests/test_VIS09e.py -k "inv_127"
1 passed, 16 deselected in 52.37s                               rc=0

tests/test_VIS09f.py -k "vis134_guards or vis146"
2 passed, 17 deselected in 166.61s (0:02:46)                    rc=0

tests/test_VIS15.py tests/test_VIS16.py tests/test_VIS19.py tests/test_VIS20.py
  -k "vis142_env01 or env01_allowlist or vis150 or vis166 or vis173"
6 passed, 45 deselected in 254.59s (0:04:14)                    rc=0

tests/test_VIS09c.py tests/test_VIS08a.py tests/test_VIS07.py tests/test_VIS13.py tests/test_ENV58.py
tests/test_ENV29c.py tests/test_VIS11.py tests/test_VIS01.py tests/test_VIS09a.py tests/test_VIS09b.py
tests/test_VIS09d.py tests/test_VIS135.py -q -m "not slow and not aggregator"
207 passed, 19 skipped in 412.17s (0:06:52)                     rc=0
(скипы: docker-verify 1+3+3 и headless-браузер 6+2+4 — в контейнере нет docker/браузера)
```

### Нативно (`.venv-tests`, `-m "not slow and not aggregator"`)

```
tests/test_VIS18.py                   24 passed in 16.67s                 (до коммита; после — вместе с VIS16 vis148: 26 passed in 25.07s)
tests/test_VIS16.py -k "vis148 or vis155…vis158" + VIS18   26 passed, 11 deselected in 25.07s
tests/test_ENV01.py -k ENV01E          2 passed, 23 deselected in 1.05s
tests/test_VIS15.py                    14 passed in 23.07s
tests/test_VIS135.py                   8 passed in 35.73s
tests/test_ENV58.py                    13 passed in 5.18s
tests/test_ENV29c.py                   10 passed in 2.63s
tests/test_VIS01.py                    33 passed in 6.89s
tests/test_VIS09a.py                   10 passed in 2.26s
tests/test_VIS11.py                    9 passed in 0.68s
tests/test_VIS13.py                    15 passed in 9.45s
tests/test_VIS09b.py                   35 passed in 25.26s
tests/test_VIS09c.py                   25 passed in 20.68s
tests/test_VIS09d.py                   12 passed in 31.63s
tests/test_VIS09e.py                   17 passed in 50.88s
tests/test_VIS09f.py                   19 passed in 91.40s
tests/test_VIS20.py                    8 passed in 120.99s (0:02:00)
tests/test_VIS16.py (до коммита)       12 passed, 1 failed — только vis148: dirty-tree до коммита; после коммита vis148 зелёный
tests/test_VIS07.py                    24 passed, 6 failed — только verify-тесты: дочерний `docker inspect` получает
                                       permission denied на npipe из песочницы pwsh; в Docker-прогоне эти тесты SKIP (docker нет)
tests/test_VIS08a.py                   25 passed, 1 failed — test_inv_vis95_build_verify (то же: docker inspect из дочернего
                                       процесса); в Docker-прогоне SKIP
(site/build_site.py rc=0, `env: lessons 24, slides 512`; design/build_tokens.py --check rc=0, `design/tokens.json: OK`)
```

## Что изменено в ре-бейзлайнах (кратко)

- `test_VIS09e`: константы слайдов → `_facts.corpus()`; `_env01_guard_problems` — обёртка; `test_inv_127` — живой
  вызов без счётчика; детекторы переведены на живой `test_ENV01.py`; `_VIS09C_ALLOWED_FNS` += `var:REPORT_TOTALS`;
  `_vis09d_guard_problems` принимает `PILOT_DECK`/`DECK_SLIDES_TOTAL` из `_facts.corpus()`.
- `test_VIS09f`: константы слайдов → `_facts.corpus()`; `PROTECTED_VIS09C_VARS = ()` + token-проверки;
  `_vis146_manifest_problems` — `_facts.tool_sha()`; VIS-146 — реестр, без счётчиков и дублей VIS-20;
  `_guard_problems` не менялся; копия `VIS09C_ALLOWED_FNS` += `var:REPORT_TOTALS`.
- `test_VIS15`: обёртка `_env01_allowlist_problems`; `test_inv_vis142_env01_allowlist` без счётчиков/списков строк;
  10 детекторов сохранены. `test_VIS16`: `VIS16_TOOL_SHA` → `_facts.tool_sha()`; VIS-150 exact — реестр;
  ADR-пины и мутанты — через `_facts.adr_revision`; детекторы VIS-150 (комментарий/дубль/лишняя/удаление) сохранены;
  `GUARD_ALLOWED['tests/test_VIS09c.py'] += var:REPORT_TOTALS`; untracked `specs/VIS-17.md` (параллельная спека) не
  считается диффом VIS-16; детектор-мутант VIS-22 в `test_inv_vis148_detectors_paths_and_guards` — под новую форму пина.
- `test_VIS19`: `PILOT_DECK` → `_facts.corpus()`; `_adr47_problems`/`_adr34_problems`/`_pin_problems` — через
  `_facts.adr_revision`; `_env01_problems` — реестр; `_CASCADE_MARKERS`/мутанты — под новую схему; в `test_vis166`
  `_vis146_manifest_problems` — token-проверка вместо байт-равенства SPEC_COMMIT.
- `test_VIS20`: `PILOT_DECK` оставлен снимком; `_adr_problems` — через `_facts`; `_env01_vis20_problems` и ENV01-блок
  test_vis173 — реестр (3 мутанта сохранены); окно VIS-20 в test_vis173 заморожено на последнем коммите задачи с
  неучётными путями (живой HEAD и учётный closing-коммит формана больше не ломают страж), учётные пути исключены;
  `tests/test_ENV58.py` убран из списка байт-равных базе VIS-20 (VIS-18 переводит его на `_facts.figure_sha`).
- `test_VIS135`: live-вызовы guard на снимке (1202–1216) заменены на реестр по живому `test_ENV01.py` с теми же
  мутантами; замороженные функции не тронуты.
- `test_VIS01`/`test_VIS09a`/`test_VIS09b`/`test_VIS11`: пины ревизий — `_facts.adr_revision(47|34)`;
  `REBASE_REPLACEMENTS` (test_VIS11) и `_vis11_rebase_line` (test_VIS09b) сохраняют историческую цепочку с финальной
  парой (`ревизия 12`→`ревизия 13`) и дополнительно допускают переход к `f'ревизия {__import__("_facts").adr_revision(47)}'`
  в VIS-22 и к «ревизия ADR: _facts.adr_revision(47)» в докстринге VIS-22; `_vis73_static_problems` требует
  `adr_revision(47)` и сверяет шапку/строку VIS-22 ADR 0047 с `_facts.adr_revision(47)`.
- `test_VIS09c`/`09d`/`08a`/`07`/`13`/`ENV58`/`ENV29c`: константы-факты → `_facts` (см. Т.3); `test_VIS08a::VIS-96`
  — итоги из `_facts.report_totals()`, нарушения — ключи + храповик (без литерала значений).

## Не ослаблено

- Реестр — источник истины; live-стражи ловят лишнюю/дублирующую/удалённую строку, комментарий в блоке, перестановку,
  не-литерал, `ALLOWED_RX = [  # mutant`; шаблоны базы сравниваются множеством и не могут быть удалены.
- Прежние детекторы в `test_VIS15` (10), `test_VIS16` (VIS-150 детекторы + ADR-мутанты), `test_VIS20` (3 мутанта),
  `test_VIS09e`/`09f`, `test_VIS09c` (VIS-79/77), `test_VIS13` (VIS-106), `test_VIS07` (VIS-67) живы (проверено
  `test_VIS18::test_vis158_old_detectors_alive` и прогонами их файлов). Замороженные снимковые функции
  `test_VIS135/136` байт-равны `f4a19f6`.
- Сравнения с источниками остались точными (`==`): sha инструмента/фигур, итоги/отпечаток, ревизии ADR, счётчики
  корпуса; подмена любого из них — красная (мутанты в `test_VIS18` и прежние детекторы).
- Инварианты не удалялись; число test-функций в изменённых файлах не меньше базы; сборка сайта rc 0; ENV01E зелёные.

## Расхождения / что стоит знать ревьюеру

1. **Разбиение исторической части на блоки.** Комментарии-заголовки разрезают исторический список не только по
   задачам, но и внутри задач (несколько групп комментариев на задачу); блоки определены как непрерывные серии
   regex-строк (имя = ID задачи; при нескольких сериях — суффиксы): `VIS-09a` + `VIS-09a-close`, `VIS-03` и `VIS-04`
   (вместо «VIS-03/04»), `VIS-07` + `VIS-07-close`, `VIS-10` + `ENV-68` + `VIS-10-close`, `VIS-135` + `VIS-135-impl`.
   Всего 35 блоков; собственные блоки VIS-09e/09f/15/16/19/20 не разрезаны и проверяются `block_problems`.
2. **Комментарии в литерале.** Спека говорит «комментарии разрешены до первой regex-строки блока / между блоками»,
   но сохранённые детекторы `test_VIS16` (комментарий перед `^specs/VIS-16\.md$`, `^specs/VIS-19\.md$`,
   `^specs/VIS-20\.md$`) обязаны оставаться красными, а исторические комментарии-заголовки в литерале есть. Реализовано:
   комментарии разрешены в историческом регионе `ENV-base` и как канонические заголовки блоков (`BLOCK_COMMENTS`,
   ровно как в историческом литерале) непосредственно перед первым шаблоном блока; любой другой комментарий
   (в т.ч. вставленный перед первым шаблоном блока) — проблема. Это строже текста спеки в части «между блоками»,
   но иначе детекторы VIS-16/VIS-135/VIS-152 были бы зелёными.
3. **`violation_limits()`.** В `tests/fixtures/viz-figures-pilot-baseline.json['lessons'][slug]` 11 ключей; функция
   возвращает ровно 7 ключей нарушений (как `VIOLATION_LIMITS` в `test_VIS07`), т.е. проекцию базы, а не словарь целиком.
4. **`test_VIS20::test_vis173` был красным уже на `c53950a`** (закрывающий учётный коммит VIS-20 `f4a19f6` менял
   `IMPROVEMENT-BACKLOG.md`/`docs/PROGRESS.md`, а `full_paths` брал живой `HEAD`). Чтобы страж VIS-20 не реагировал на
   новые задачи и учёт, окно заморожено на последнем коммите VIS-20 с неучётными путями, учётные пути исключены;
   `tests/test_ENV58.py` убран из frozen-байт-списка (его правка — законная часть VIS-18). Инвариант VIS-20 сохранён.
5. **`test_VIS16::test_inv_vis148_boundaries_and_frozen_areas`** смотрит `git status` и untracked; параллельная спека
   `specs/VIS-17.md` (untracked, архитектор VIS-17, в коммит VIS-18 не включена) исключена из untracked-диффа VIS-16.
6. **`test_VIS19::test_vis166`**: `_vis146_manifest_problems` больше не байт-равна коммиту спеки VIS-19, т.к. в ней
   по Т.3 убран старый sha-литерал (теперь `_facts.tool_sha()`); проверка заменена наборами токенов (условия
   функции сохранены), `_fig_tree_problems` по-прежнему байт-равна.
7. **`_VIS09C_ALLOWED_FNS`/`VIS09C_ALLOWED_FNS`** дополнены `var:REPORT_TOTALS` (иначе snapshot-страж VIS-127 считал
   перевод REPORT_TOTALS на `_facts` нарушением); `_VIS09D_F2_ALLOWED` не менялся.
8. **Нативные падения только из-за Docker CLI из дочернего процесса** (`test_VIS07` verify ×6, `test_VIS08a::vis95`):
   `docker inspect` из subprocess получает `permission denied … dockerDesktopLinuxEngine`, хотя `docker run` из pwsh
   работает. В Docker-контейнере эти тесты штатно SKIP (нет docker CLI) — Docker-прогон фактовых файлов: 207 passed, 19 skipped.
9. **`test_VIS18` пинит текущие `adr_revision(47) == 13`, `adr_revision(34) == 8`** (VIS-156.4 спеки «на текущем
   дереве»): будущая задача смены ревизии ADR обновит эту одну проверку VIS-18, остальные стражи — нет.
10. **Не запускалось:** полный набор `pytest tests/ -q`, агрегаторы `-m aggregator`, браузерные проверки (Chrome),
    перевыгонка фигур. По решению заказчика — лёгкий контур.

## Следующий шаг

Тестер: `tests/test_VIS18.py` и точечные стражи (логи лёгкого контура выше), отчёт `reports/tester-VIS-18.md`;
ревьюер: чтение диффа + 2–4 точечных прогона, вердикт `reports/reviewer-VIS-18.md`.
