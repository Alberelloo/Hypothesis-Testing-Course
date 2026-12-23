# Тестер · VIS-26, пакет 9 — лекция 09 «Последовательное тестирование»

**База:** `main`, HEAD `402dcfd7`. **Спека:** specs/VIS-26-09.md §9. **Пакетный тест:** `tests/test_VIS26_09.py`
(5 тестов; VIS-193.09…VIS-196.09). Окружение: `.venv-tests`, `PYTHONUTF8=1`,
`TEMP=TMP=<repo>\site_out\v2609\temp`, `-p no:cacheprovider`. Docker-тесты из .venv-tests не запускались
(permission denied — среда); Docker-перевыгонка l09 выполнена системным Python 3.13 (см. отчёт кодера).

## 1. Пакетный тест (зелёный)

```
.venv-tests\Scripts\python.exe -m pytest tests\test_VIS26_09.py -q -p no:cacheprovider
.....                                                                    [100%]
5 passed in 41.47s
```

| Тест | Инвариант | Что проверено |
|---|---|---|
| `test_vis193_09_coverage_and_deck` | VIS-193.09 | колода marked/draft=false, 11 слайдов §3, 8 секций, TOC 17 пунктов (12 блоков H2/H3 = 10 треб. + 2 служ.), покрытие 10/10, TITLE_NEW_SLIDES, наследование section 7–9 = «Сравнение подходов»; детекторы (пропажа слайдов 1/7/8/10, переименование title/section, ATX → TOC 13, метка служ. `2KrY1cUtOPUB`/тяжёлой `b16-reserve-md`, снятие метки `p1`/`b16-conclusion`, перестановка `vis26-09-reserve`) — красные; in-memory модель с фигурами/кадрами равна собранной |
| `test_194_09_texts_composition_figures` | VIS-194.09 | 11 слайдов: TC/FRAGMENTS/FIGS/TITLES/LAYOUTS/SECTIONS/CARDS; 63 ячейки, 63 id, 18 меток (11 slide + 7 fragment), 9 новых md (sha/tc/only/metadata/состав/без ATX/bold-лид у slide/4–5 пунктов/якорь after); `NUM_SOURCES` 70 токенов подтверждены `source+outputs` базовых ячеек, лишних нет; манифест l09: 7 figures / 3 interact, `figures` и `_strip_t(interact)` равны `402dcfd7`; 13 static-файлов + 29 кадров interact + numbers.md + report + baseline + preview байт-в-байт; детекторы (число/пункт/6 пунктов/ATX/лишняя и снятая метка/сдвиг якоря/id) — красные |
| `test_vis194_09_browser_fill_overflow` | VIS-194.09 (Chrome) | 11 слайдов 1280×900: `_page_contract_problems == []`; layouts title 2 / text 9; `FILL_DEBT_09 = {1,2,3,4,5}` (порог 0.5 не понижен), min fill 0.405 (слайд 1); `SHRUNK_OK_09 == {}` (body 32px, title 48px); minNonScript 20; bodyClientWidth 1824; dots 11, «N / 11», blockText == section; пилотные реестры 02/16 не расширены; детекторы роста долга/сжатия/overflow — красные |
| `test_vis195_09_production` | VIS-195.09 | 63 ячейки/id, 18 меток; слой VIS-26: keys `['01','16','03','04','05','06','07','09']`, cells {}, marks **118**, new **151** (148 md + 3 code: +9/+9 у 09), `_pinned_vis26_layer_errors == []`, `_pinned_vis26_new_cell_errors('09') == []`; манифест l09: `_verify_lesson == []`, `notebook_sha256 == 5f86d07a…f2fd`, `cache_key == 51478fe6…6230` (new ≠ old), tool/requirements/docker прежние, diff ⊆ {cache_key, notebook_sha256, interact}; 13 static-файлов + 29 кадров interact + numbers.md + report + baseline + preview байт-в-байт `402dcfd7`; ADR 0047 рев. 26, 0034 рев. 19, 0048 + «VIS-26, пакет 9», 0049 + дополнение; allowlist 506; tests/README обновлён; детекторы (sha тезиса, sha записи слоя, id в INSERTED_CELL_IDS, notebook_sha256/cache_key манифеста, ревизии ADR) — красные |
| `test_vis196_09_boundaries` | VIS-196.09 | `git diff PKG_BASE` ⊆ разрешённых путей §8; ноутбуки других занятий и практики равны `402dcfd7`; существующие 54 ячейки 09 байт-в-байт (metadata кроме slideshow у 9, все slide), 9 новых md — ровно `{cell_type, metadata{id, slideshow}, source}` без top-level id; `l09-sources` последняя, `b16-conclusion` предпоследняя; TOC 17 пунктов (12 блоков), чтение 17, groups `[]`; figures/l09 изменён только `manifest.json`; frozen-области не тронуты; `tests_changed ⊆ REBASE_NODES_09`; число `assert` в ре-бейзлайн-узлах не уменьшено; слой/мастер не ослаблены; мастер ловит пропажу покрытия 09 |

## 2. Chrome-факты (1280×900, 11 слайдов)

`site_out/vis26-09-shots/tester-browser-facts.json` (ignored; перезаписан тестом):
`fill` по слайдам 1–9: 0.405, 0.466, 0.420, 0.461, 0.462, 0.564, 0.523, 0.569, 0.902; слайды 0 и 10 — title (fill 1).
`bodyVar` 32px / `titleVar` 48px у всех; `minNonScript` 20; `bodyClientWidth` 1824; `dots` 11; `numText` «N / 11»;
`blockText == section`; `indicator` false у всех; `over = ∅`.

Скриншоты (Chrome headless 1600×900, обе темы): `site_out/vis26-09-shots/l09-{01,06,09}-{light,dark}.png`
+ `screenshots.json` (ignored). Слайд 1 — «Проблема подглядывания» (фрагмент с числами 0.049/0.195/0.38/0.531),
слайд 6 — «Сравнение подходов» (фрагмент с таблицей A/A и MDE), слайд 9 — «Траектория статистики и граница
остановки» (ATX + фрагмент с пересечениями/FRP/размером).

## 3. Каскадные узлы (лёгкий контур)

| Тест | Результат | Примечание |
|---|---|---|
| `tests/test_VIS26.py` (`-m "not slow and not aggregator"`) | 4 passed | мастер: DONE 9, DEBT 8/116, ADR 26/19, слой 118/151 |
| `tests/test_VIS30.py` | 7 passed | CORPUS 512/502/1967/369/196, layouts 149/306/28/19, VIS-205…208 |
| `tests/test_VIS26_09.py` | 5 passed | пакет |
| `tests/test_VIS26_01/16/03/04/05/06/07.py` (`-k "vis195 or vis196"`) | 14 passed | production/boundaries обновлены под пакет 9 |
| `tests/test_VIS09b.py`, `test_VIS09c.py` (`vis29/77/78/80`) | passed | 09 — marked-колода |
| `tests/test_VIS09e.py`, `test_VIS13.py` | passed | без изменений (083) |
| `tests/test_VIS09f.py` (`-k "not vis134"`) | passed | VIS-130: 117/61/2, HTML 95/59, stream_l09 == [] |
| `tests/test_VIS11.py` | 9 passed | ADR 0034 D3.1/0047 D8, слой 118/151, ревизии 26/19 |
| `tests/test_VIS16.py` | 13 passed | layouts 149/306/28/19, deck 502, манифест l09 — ветка sha/cache/timings |
| `tests/test_VIS17.py` | 10 passed | layouts 502, манифест l09, notebooks skip 09 |
| `tests/test_VIS18.py` (`-k "not diff_within"`) | 23 passed | corpus deck 502, rev 26/19; `test_vis158_diff_within_spec_and_required_paths` проверяется после коммита (рабочий дифф) |
| `tests/test_VIS19.py`, `test_VIS20.py`, `test_VIS22.py`, `test_VIS25.py` | passed (кроме известных browser-красных) | layouts/deck/ADR; VIS-25 screenshots — пре-существующий красный (нет site_out/vis25-shots) |
| `tests/test_VIS27.py`, `test_VIS28.py` (кроме 2 известных `l02_cell36_dom`), `test_VIS08a.py` (кроме docker `vis95` и `vis99` — исправлено) | passed | VIS-27: 1967/502, changed_fig + l09 manifest |
| `tests/test_VIS21.py`, `test_VIS23.py`, `test_VIS24.py`, `test_VIS29.py` | passed | whitelist'ы расширены путями пакета 9 |
| `tests/test_VIS07.py` (`-k "vis19"`) | 2 passed | 09: новые id = 3 VIS-07 + 9 vis26-09-*, существующие = база + 9 меток; docker-тесты `vis21/vis65` — среда (.venv-tests) |
| `tests/test_ENV06.py`, `test_ENV40.py`, `test_ENV67.py`, `test_ENV31.py`, `test_ENV33.py`, `test_ENV57c.py`, `test_ENV01.py` | passed | группы 09 нет; TOC 09 17 пунктов; l09-sources последняя |
| `tests/test_AI_core_untouched.py -k "vis26"` | 2 passed | слой VIS-26 + детекторы 09 |
| `tests/test_AI_core_untouched.py -k "vis30 or vis25 or vis07 or vis09 or core"` | часть падений — среда/пре-существующие (env09e/env42b/env37d/neg_8_p3_stub — слои 07/П3 и docker/env, не VIS-26) | `test_vis26_*` зелёные; полный набор не запускался |

Известные пре-существующие красные (не чинились): `test_VIS09f::test_inv_vis134…` (site/build_site.py после
README-PR), `test_VIS22::test_vis181_browser_figures_and_screenshots` (нет ignored site_out/vis22-shots),
`test_VIS25::test_vis191_freshness_and_browser` (нет ignored site_out/vis25-shots),
`test_VIS08a::test_inv_vis95_build_verify` и docker-тесты VIS07/VIS06 из .venv-tests (permission denied),
`test_VIS28::test_vis199_l02_cell36_dom` + детектор (следствие VIS-30 по 02), B05/B13_P5/ENV34e_b (среда).
Полный набор и Docker-тесты не запускались (лёгкий контур).

## 4. Вывод

Все 5 пакетных тестов и мастер зелёные; каскадные узлы обновлены по факту, инварианты и детекторы сохранены
(число assert не уменьшено). Пакет готов к приёмке.
