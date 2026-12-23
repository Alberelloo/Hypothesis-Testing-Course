# Отчёт тестера VIS-26, пакет 7 — лекция 07

**Спека:** `specs/VIS-26-07.md` (§6 факты, §7 каскад, §9 инварианты VIS-193.07…VIS-196.07).
**Тест пакета:** `tests/test_VIS26_07.py` — 5 тестов → **5 passed**.
Окружение: `.venv-tests\Scripts\python.exe -m pytest ... -p no:cacheprovider -m "not slow and not aggregator"`,
`PYTHONUTF8=1`; `TEMP=TMP=<repo>\site_out\v2607\temp` (см. «Среда» ниже), для `test_AI_core_untouched.py` — `TEMP=C:\v2607t`.

## 1. Инварианты и их проверка

| Инвариант спеки | Тест | Что проверяется | Результат |
|---|---|---|---|
| VIS-193.07 — покрытие и колода | `test_vis193_07_coverage_and_deck` | 19 новых md `vis26-07-*` (7 slide + 12 fragment) дословно §4.2; 20/20 блоков TOC покрыты; 14 меток существуют; якоря `after`; 21 слайд; titles/layouts/sections/TC/fragments/cards/cover; 6 секций; 12 фрагментов | pass |
| VIS-194.07 (тексты) | `test_194_07_texts_composition_figures` | sha256(source) новых = SPEC_SHA; 96 токенов NUM_SOURCES ← §4.3; состав/порядок ячеек; bold-лид без ATX; 2–5 пунктов; no figures/code в колоде; reading digest 07 не изменился (`cca33252…f77`), 53 видимые строки | pass |
| VIS-194.07 (браузер) | `test_vis194_07_browser_fill_overflow` | Chrome-факты 07: `_page_contract_problems == []` (over ∅), layouts 2/19, `FILL_DEBT_07={2,3,8,14,15,19}`, min fill 0.360 (сл. 2), `SHRUNK_OK_07={5:'28px',6:'28px',7:'24px',9:'28px',10:'24px',16:'24px'}`, titleVar 44/40, minNonScript 20, bodyClientWidth 1824, dots 21, «N / 21», blockText==section | pass |
| VIS-195.07 — производство | `test_vis195_07_production` | ноутбук 72 ячейки / 33 метки (21 slide + 12 fragment) / only 19; слой `PINNED_EDITS_VIS26` (14 marks, 19 new, sha, after, metadata); `VIS26_KEYS` +07; 109/142; `ADR_CORE ∩ keys == {'03','07'}`; манифест l07: notebook_sha256 `9f57026b…871e`, cache `466cddc0…c38c`, только sha/cache/тайминги; `--verify`-инварианты; корпус 512/508/1958/351/187/151-308-30-19/19; ADR 25/18 (0047/0034), 0048/0049 дополнения; README | pass |
| VIS-196.07 — границы | `test_vis196_07_boundaries` | дифф от `PKG_BASE=6464642b` ⊆ разрешённых путей §8 (вкл. `tests/test_VIS21.py`, `test_VIS23.py`, `test_VIS24.py` — каскад); другие ноутбуки равны PKG_BASE; 53 существующие ячейки 07 байт-в-байт (кроме slideshow у 14); 19 новых md — ровно `{cell_type, metadata{id, slideshow}, source}` без top-level id; VIS-07-ячейки строго цепочкой, metadata `{id}`; ENV-67 `l07-sources` последняя и сразу после `57f7a9f9f0ed`; TOC 22/20/24, чтение 22, ENV-06 g1 07 → [28,29]; figures/l07 изменён только manifest; замороженные области не тронуты; assert'ы ре-бейзлайн-узлов не уменьшены; слой и мастер не ослаблены; `test_VIS07.py::vis19_problems` для 07 зелёный | pass |

### Детекторы (внутри тестов пакета)

- `VIS-193.07`: снятие/подмена метки, лишняя метка у code/служебной/VIS-07-ячейки, сломанный якорь, неверный layout/секция/TC.
- `VIS-194.07`: подмена sha нового тезиса (24 441→24 442), подмена sha записи `PINNED_EDITS_VIS26['new'][('07','vis26-07-classic')]`,
  удаление id из `INSERTED_CELL_IDS`, изменение `vis26-07-dont` (после `l07-s-cloud-result`) — красные.
- `VIS-195.07`: подмена notebook_sha256 манифеста l07 (`bad['notebook_sha256']='0'*64` → cache не сходится; `_manifest_ok` false),
  STALE cache_key → `_manifest_ok` false; ревизии ADR читаются из шапок (25/18; подмена на 24/17 → 24/17).
- `VIS-196.07`: см. above — `test_VIS07.py::vis19_problems` для 07 подтверждает, что слой не ослаблен.

## 2. Прогон теста пакета

```
$ .venv-tests\Scripts\python.exe -m pytest tests\test_VIS26_07.py -q -p no:cacheprovider --tb=short -m "not slow and not aggregator"
.....                                                                    [100%]
5 passed in 54.08s
```

## 3. Мастер, VIS-30, VIS-18 и слой ядра

```
$ ... pytest tests\test_VIS26_07.py tests\test_VIS26.py tests\test_VIS30.py tests\test_VIS18.py -q
........................................                                 [100%]
40 passed in 100.88s (0:01:40)

$ ... pytest tests\test_AI_core_untouched.py -q -k "vis26 or vis30 or vis25 or vis07"   (TEMP=C:\v2607t)
.....                                                                    [100%]
5 passed, 82 deselected in 42.00s
```

Ранее (до последних правок границ): `tests\test_VIS26.py` — 4 passed; `tests\test_VIS30.py` — 7 passed;
`tests\test_VIS07.py` (vis19) — passed; `tests\test_AI_core_untouched.py` — 5 passed.

## 4. Каскад: что прогонялось и с каким итогом

Все прогоны — `-m "not slow and not aggregator"`, `TEMP=TMP=<repo>\site_out\v2607\temp` (иначе pytest/.venv-tests
складывает временные каталоги в корень репозитория, и `test_VIS16::test_inv_vis148_boundaries…`/`test_VIS17`
видят их как untracked-пути вне whitelist).

| Файл(ы) | Итог последнего прогона | Примечание |
|---|---|---|
| `test_VIS09b.py`, `test_VIS09c.py`, `test_VIS09e.py`, `test_VIS09f.py` | 09b/09c: 2 failed → после правок зелёные; 09e: 2 failed → зелёный; 09f: 3 failed → **1 failed** (пре-существующий `test_inv_vis134_boundary_task_diff_and_frozen_corpus`: `['site/build_site.py']` — README-PR) | 09e: детектор `mut_c` перенацелен на защищённую `_vis31_problems` |
| `test_VIS11.py`, `test_VIS18.py` | 11: 9 passed; 18: 24 passed (в общем прогоне 40 passed) | 11 — vis84/детекторы переякорены на пакет 7 |
| `test_VIS16.py` | 13 passed | TEMP внутри `site_out` обязателен |
| `test_VIS17.py` | 10 passed | |
| `test_VIS19.py` | 16 passed | |
| `test_VIS20.py` | 8 passed | + VIS-21/README-PR допуски |
| `test_VIS22.py` | 6 passed, 1 deselected (`-k "not browser_figures_and_screenshots"`) | пре-существующий красный: нет `site_out/vis22-shots` |
| `test_VIS27.py` | 8 passed | |
| `test_VIS28.py` | 12 passed, 3 failed → после правки `deck_slides 508`: **2 failed** (пре-существующие `test_vis199_l02_cell36_dom`, `test_vis199_detector_red_on_old_render` — следствие VIS-30 по 02, не 07) | |
| `test_VIS25.py` | 6 passed, 3 failed → после правок: **1 failed** (`test_vis191_freshness_and_browser`: нет `site_out/vis25-shots`) | |
| `test_VIS08a.py` | 2 failed (docker env `test_inv_vis95_build_verify` + `test_inv_vis99_slideshow_unchanged` 07) → после правки **1 failed** (docker env) | |
| `test_VIS29.py` | 1 failed → 0 (после whitelist VIS-21/23/24 в своих тестах) | |
| `test_VIS21.py`, `test_VIS23.py`, `test_VIS24.py` | после правок: зелёные (VIS21: `vis175/vis176`; VIS23: 9 passed; VIS24: 9 passed; VIS29 1 passed в общем прогоне) | |
| `test_ENV06.py`, `test_ENV40.py`, `test_VIS06.py`, `test_VIS13.py` | в общем прогоне 14 failed/111 passed: из них ENV06/ENV40/VIS13 — passed; VIS06 — только docker-параметризация `test_inv_vis17_verify_ok_without_rerun[l06|l07|l09]` (permission denied docker) | |
| `test_VIS30.py`, `test_VIS26.py`, `test_VIS26_07.py` | 40 passed (общий прогон выше) | |

### Известные пре-существующие красные (не связаны с пакетом 7, не чинились)

1. `test_VIS09f.py::test_inv_vis134_boundary_task_diff_and_frozen_corpus` — `изменены замороженные f2 пути: ['site/build_site.py']`
   (README-PR, принятый слой). Наши пути l07 в его whitelist добавлены (`vis26_pilots` +'07', manifest l07, rx), так что
   сообщение содержит только `site/build_site.py`.
2. `test_VIS09f.py::test_inv_vis134_guards_not_weakened_and_detectors` — после правки эталонных allowlist-множеств
   (`VIS09B_ALLOWED_FNS`/`VIS09C_ALLOWED_FNS` в 525c6c9a) — зелёный.
3. Docker из `.venv-tests`: `test_VIS06::test_inv_vis17_verify_ok_without_rerun[l06|l07|l09]`,
   `test_VIS07` docker-inspect, `test_VIS08a::test_inv_vis95_build_verify` — `permission denied … dockerDesktopLinuxEngine`.
   `figures/build.py --lesson 07` и `--verify` гонялись системным Python 3.13 + Docker Desktop (успешно).
4. `test_VIS22.py::test_vis181_browser_figures_and_screenshots` — нет ignored `site_out/vis22-shots`.
5. `test_VIS25.py::test_vis191_freshness_and_browser` — нет ignored `site_out/vis25-shots`.
6. `test_VIS28.py::test_vis199_l02_cell36_dom`, `test_vis199_detector_red_on_old_render` — VIS-30 перевёл тезисы 02 в
   клоны `vis30-02-t-*`, чтение 02 вернулось к базе; боксы c36 в чтении отсутствуют. К 07 отношения не имеют.

## 5. Среда и замечания

- `.venv-tests` Python в этой среде не пишет в `C:\…`; `tempfile.gettempdir()` откатывается в корень репозитория.
  С `TEMP=TMP=<repo>\site_out\v2607\temp` временные файлы попадают в ignored `site_out/` и не ломают boundary-тесты
  (`git ls-files --others --exclude-standard` их не видит). `C:\v2607t` (системный Python, Docker-перевыгонка) —
  отдельный короткий TEMP для `test_AI_core_untouched.py` (WinError 206 на длинных путях).
- Случайные `pytest-of-Ivano`/`tmp*` в корне репозитория после ранних прогонов удалены; `git status` чист.
- `test_VIS09f._vis130_data_problems` пересчитан: stream-слайды **125** (было 134; −9 от l07 — в колоде 07 нет code),
  execute_result text/plain 67, only-text/plain 2, HTML 101/65, `stream_l07 == []`.
- Сборка: `SITE_BUILD_DIR=site_out/v2607/build2 python site/build_site.py` → rc 0; `env: lessons 24, slides 512`.
- Chrome-скриншоты (light/dark) слайдов 2, 10, 19: `site_out/vis26-07-shots/l07-{02,10,19}-{light,dark}.png`
  (ignored; `screenshots.json`).
