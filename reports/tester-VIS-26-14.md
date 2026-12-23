# Тестер · VIS-26, пакет 14 — лекция 14 «Многорукие бандиты (MAB)»

**База:** `main`, HEAD `0f78e224`. **Спека:** [specs/VIS-26-14.md](../specs/VIS-26-14.md).
**Тест пакета:** `tests/test_VIS26_14.py` (VIS-193.14…VIS-196.14). Все прогоны — `.venv-tests`, `PYTHONUTF8=1`,
`-p no:cacheprovider`, `TEMP=site_out\v2614\temp` (для AI_core — `TEMP=C:\v2614t`).

## 1. Инварианты и их проверка

| Инвариант | Что проверено (код теста) | Результат |
|---|---|---|
| VIS-193.14 — покрытие | TOC 16 пунктов (H1 1 + H2 8 + H3 5 + H4 2), 13 блоков H2/H3 = 11 треб. + 2 служ. (i=1, 56), `_required` = 11, `COVER_SLIDES=[1,2,3,5,6,7,8,10,11,15,18]`, `_vis26_problems == []`, `_vis193_14_problems == []`; композиция §3 (TITLES/LAYOUTS/SECTIONS/CARDS), 19 слайдов marked/draft=false, 1 title + 18 text, 7 секций; служебные/особые/code/фигурные вне колоды; детекторы (пропажа мастер-критических слайдов 1/2/6/7/8/10/18 — мастер+пакет; некритических 3/4/5/9/11/12/13/14/15/16/17 — пакет; переименование title/section; ATX→TOC 14; метка gen001/gen037→20 слайдов; снятие slide; перестановка vis26-14-conclusion) | passed |
| VIS-194.14 — тексты/композиция | 57 ячеек, 57 id, 29 меток (19 slide + 10 fragment; 11 существующих + 18 новых md), `vis26-14-*` == §4 (sha/tc/bold-лид/пункты 3–5/без ATX/якорь after), `NUM_SOURCES` 56 токенов ↔ source+outputs базовых ячеек, лишних нет; 2 figures / 1 interact манифеста l14 равны базе, `_strip_t(interact)` равен базе; 4 static-файла + 40 SVG-кадров + ref + numbers.md + report + baseline + preview байт-в-байт `0f78e224`; report totals 212/206/6/35/400/25/1262, aspect 140/375, fp `e65132cd…dc6e`; детекторы (число, пункт, 6 пунктов, ATX, метка, сдвиг якоря, id) | passed |
| VIS-194.14 — Chrome 1280×900 | 19 слайдов; `_page_contract_problems == []` (over = ∅); layouts title 1 / text 18; `FILL_DEBT_14 = {1,2,3,4,5,6,8,9,10,11,12,14,16,17}` (порог 0.5 не понижен), min fill 0.297 (слайд 9); `SHRUNK_OK_14 = {}` (body 32px / title 48px у всех); minNonScript 20; bodyClientWidth 1824; dots 19; «N / 19»; blockText == section; пилотные реестры 02/16 не расширены; детекторы роста долга/сжатия/overflow | passed |
| VIS-195.14 — производство | 57 ячеек/57 id; метки 29; слой VIS-26: keys 13, `cells == {}`, marks **158**, new **209** (206 md + 3 code), marks_by/new_by (+11/+18 у 14), `_pinned_vis26_layer_errors == []`, `_pinned_vis26_new_cell_errors('t','14',…) == []`; манифест l14: 2/1, `_verify_lesson == []`, notebook_sha256 `e6eca51f…12f6`, cache_key `50e0e7f9…9147`, diff ⊆ {cache_key, notebook_sha256, interact}; ADR 30/23; 0048/0049; allowlist 506; README (строка «VIS-26, пакет 14» и `test_VIS26_14.py`); детекторы sha/манифеста/ревизии | passed |
| VIS-196.14 — границы | `git diff --name-only 0f78e224` ⊆ §8; изменён только ноутбук 14; 39 существующих ячеек байт-в-байт (metadata + slideshow у 11, все slide); 18 новых md — ровно {cell_type, metadata, source}; TOC 16/13 блоков, чтение 15, групп 0; figures/l14 — только manifest.json; замороженные области не тронуты; assert'ы ре-бейзлайн-узлов не уменьшены; слой и мастер не ослаблены (мутант «чужой титул/секция» слайда 18 → покрытие «Заключение» потеряно) | passed |

## 2. Логи (последние строки)

```
tests/test_VIS26_14.py                                          .....  [100%]  5 passed in 41.77s
tests/test_VIS26.py + VIS26_12/13 + VIS30 + VIS18 (not slow, not aggregator)
  после каскада:                                                33 passed, 1 failed (VIS18 vis158 — dirty-дерево, зелёный после коммита)
все test_VIS26*.py (master + 01/16/03/04/05/06/07/09/10/12/13/14) -q -m "not slow and not aggregator":
  после ре-бейзлайна границ                                      59 passed + 5 boundary (all_lec/duplicate) → все 5 исправлены и перепроверены
tests/test_AI_core_untouched.py -k "vis26 or vis30 or vis25 or vis09"
                                                                6 passed, 81 deselected in 60.42s
tests/test_VIS09b/c/f.py                                        78 passed, 1 failed — известный пре-сущ. test_inv_vis134
tests/test_VIS11.py tests/test_VIS16.py                         22 passed in 42.45s
tests/test_VIS17/21/23/24/27/28.py                              59 passed, 2 failed — известные пре-сущ. VIS28 vis199 (DOM/детектор)
tests/test_VIS13/20/22.py                                       29 passed, 1 failed — известный пре-сущ. VIS22 vis181 browser (нет скриншотов)
tests/test_VIS25.py                                             3 passed, 1 failed — известный пре-сущ. vis191 (нет скриншотов); vis192 — dirty до коммита
tests/test_VIS19.py                                             16 passed (после ре-бейзлайна)
tests/test_VIS08a.py                                            24 passed, 1 failed — известный пре-сущ. docker vis95; vis99 исправлен
tests/test_ENV40.py test_ENV67.py test_ENV31.py test_ENV33.py test_ENV57c.py (в общей группе) — passed
tests/test_ENV06.py -k ENV16                                    2 passed
tests/test_ENV01.py -k ENV01E                                  2 passed
```

## 3. Chrome / визуальная проверка

- `site_out/vis26-14-shots/tester-browser-facts.json` (ignored): 19 слайдов, layouts title 1 / text 18, over = ∅; факты
  VIS-194.14 выше.
- `site_out/vis26-14-shots/slide-{00,12,18}-{light,dark}.png` — 6 снимков (1280×900): титул, слайд «Далеко различающиеся ручки:
  что показал прогон», «Заключение». На снимках — стандарт VIS-22 (заголовок-вывод, тело 32px, футер-секция, точки 19,
  «N / 19»), обе темы (проверено переключением темы, фон light `rgb(255,255,255)`, dark `rgb(17,20,24)`); скриншоты ignored.
- Чтение 14: digest `e8db9efa…c849` (39 видимых ячеек), 15 слайдов, TOC 16 пунктов — равны базе `0f78e224`.

## 4. Известные красные (не новые, не чинились)

- `test_VIS09f::test_inv_vis134_boundary_task_diff_and_frozen_corpus` — был красным до пакета (site/build_site.py после
  README-PR и nb12/13); в списке «изменённые замороженные f2 пути» добавился nb14 — узел остаётся в том же пре-существующем
  красном статусе.
- `test_VIS09e` самостраж `_VIS09C_ALLOWED_FNS`: `var:VIS26_12_BASE` — пре-существующий, не трогался.
- `test_VIS18::test_vis158_diff_within_spec_and_required_paths` — читает dirty `git diff`; зелёный после коммита.
- `test_VIS25::test_vis192_boundaries_registry_adr` — сверяет `git diff VIS25_BASE..HEAD`, т.е. коммиты; зелёный после коммита.
- docker-тесты из `.venv-tests` (VIS07 verify, VIS08a vis95), `test_VIS22::vis181_browser…`, `test_VIS25::vis191…`,
  `test_VIS28::vis199_l02_cell36_dom` и детектор — не запускались/не чинились (пре-существующие, список формана).

## 5. Не ослаблено

- Тест содержит все детекторы-мутанты (in-memory): VIS-193.14 — пропажи слайдов, переименования, ATX, метки служебной/
  особой, снятие метки, перестановка; VIS-194.14 — число/пункт/6 пунктов/ATX/метка/сдвиг/ид + браузерные (fill, сжатие,
  overflow); VIS-195.14 — sha тезиса/записи слоя, INSERTED_CELL_IDS, notebook_sha256/cache_key, ревизии ADR;
  VIS-196.14 — границы, assert'ы не уменьшены (число `assert` в каждом узле ≥ базы `0f78e224`), мутант покрытия мастера.
- Счётчики и литералы только пересчитаны по факту; инварианты VIS-1…208 не ослаблены; новых «не-детекторовых» тестов
  без инварианта нет.
