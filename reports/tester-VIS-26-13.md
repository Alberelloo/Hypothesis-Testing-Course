# Тестер · VIS-26, пакет 13 — лекция 13 «Байесовские A/B тесты»

**База:** `main`, HEAD `548e5108`. **Спека:** [specs/VIS-26-13.md](../specs/VIS-26-13.md).
**Тест пакета:** `tests/test_VIS26_13.py` (VIS-193.13…VIS-196.13). Все прогоны — `.venv-tests`, `PYTHONUTF8=1`,
`-p no:cacheprovider`, `TEMP=site_out\v2613\temp` (для AI_core — `TEMP=C:\v2613t`).

## 1. Инварианты и их проверка

| Инвариант | Что проверено (код теста) | Результат |
|---|---|---|
| VIS-193.13 — покрытие | TOC 23 пункта (H1 1 + H2 6 + H3 6 + H4 10), 12 блоков H2/H3 = 10 треб. + 2 служ. (i=1, 96), `_required` = 10, `COVER_SLIDES=[1,2,3,5,7,8,14,16,17,18]`, `_vis26_problems == []`, `_vis193_13_problems == []`; композиция §3 (TITLES/LAYOUTS/SECTIONS/CARDS), 19 слайдов marked/draft=false, 2 title + 17 text, 5 секций; служебные/особые/code/фигурные вне колоды; детекторы (пропажа слайдов 2/4/6/10/13/16 — пакет, 3/5/8/14/18 — мастер+пакет; переименование title/section; ATX→TOC 13; метка gen001/ee2jHH8MKbfc→20 слайдов; снятие slide; перестановка vis26-13-conclusion) | passed |
| VIS-194.13 — тексты/композиция | 97 ячеек, 97 id, 27 меток (19 slide + 8 fragment; 10 существующих + 17 новых md), `vis26-13-*` == §4 (sha/tc/bold-лид/пункты 3–5/без ATX/якорь after), `NUM_SOURCES` 75 токенов ↔ source+outputs базовых ячеек, лишних нет; 17 figures / 1 interact манифеста равны базе, `_strip_t(interact)` равен базе; 34 static + 19 кадров + ref + numbers.md + report + baseline + preview байт-в-байт `548e5108`; report totals 212/206/6/35/400/25/1262, aspect 140/375, fp `e65132cd…dc6e`; детекторы (число, пункт, 6 пунктов, ATX, метка, сдвиг якоря, id) | passed |
| VIS-194.13 — Chrome 1280×900 | 19 слайдов; `_page_contract_problems == []` (over = ∅); layouts title 2 / text 17; `FILL_DEBT_13 = {3,7,8,9,10,11,13,14,16}` (порог 0.5 не понижен), min fill 0.36 (слайд 14); `SHRUNK_OK_13 = {1:'28px'}` (titleVar 44px), прочие body 32px / title 48px; minNonScript 20; bodyClientWidth 1824; dots 19; «N / 19»; blockText == section; пилотные реестры 02/16 не расширены; детекторы роста долга/сжатия/overflow | passed |
| VIS-195.13 — производство | 97 ячеек/97 id; метки 27; слой VIS-26: keys 12, `cells == {}`, marks **147**, new **191** (188 md + 3 code), marks_by/new_by (+10/+17 у 13), `_pinned_vis26_layer_errors == []`, `_pinned_vis26_new_cell_errors('t','13',…) == []`; манифест l13: 17/1, `_verify_lesson == []`, notebook_sha256 `eb8c08e7…b30c`, cache_key `4fa6cd63…e29f`, diff ⊆ {cache_key, notebook_sha256, interact}; ADR 29/22; 0048/0049; allowlist 506; README (строка «VIS-26, пакет 13» и `test_VIS26_13.py`); детекторы sha/манифеста/ревизии | passed |
| VIS-196.13 — границы | `git diff --name-only 548e5108` ⊆ §8; изменён только ноутбук 13; 80 существующих ячеек байт-в-байт (metadata + slideshow у 10, все slide); 17 новых md — ровно {cell_type, metadata, source}; TOC 23/12 блоков, чтение 22, групп 0; figures/l13 — только manifest.json; замороженные области не тронуты; assert'ы ре-бейзлайн-узлов не уменьшены; слой и мастер не ослаблены (мутант «чужой титул/секция» слайда 18 → покрытие «Заключение» потеряно) | passed |

## 2. Логи (последние строки)

```
tests/test_VIS26_13.py                                          .....  [100%]  5 passed in 43.62s
tests/test_VIS26.py + VIS26_01/16/03/04/05/06/07/09/10/12/13 (not slow, not aggregator)
                                                                ... 50 passed (после ре-бейзлайна тестов пакета)
tests/test_AI_core_untouched.py -k "vis26_pinned_layer_guards or neg_vis26_pinned_detectors"
                                                                ..    2 passed in 38.49s
tests/test_VIS30.py                                             (в сводке) passed
tests/test_VIS09b/c/e/f, VIS11/16/17/18/21/23/24/27/28/29 — точечно/файлами (не полный набор):
  VIS27+VIS09f+VIS11+VIS16+VIS17 после финальных правок        157 passed (VIS18::vis158 — только dirty-дерево; см. §4)
  VIS16/17/18 повторно (adr/rev pins)                          ....  4 passed in 51.05s
tests/test_ENV40.py tests/test_ENV67.py tests/test_ENV31.py tests/test_ENV33.py tests/test_ENV57c.py
                                                                84 passed in 161.81s
tests/test_ENV06.py -k ENV16                                    2 passed
tests/test_ENV01.py -k ENV01E                                  2 passed
```

## 3. Chrome / визуальная проверка

- `site_out/vis26-13-shots/tester-browser-facts.json` (ignored): 19 слайдов, layouts title 2 / text 17, over = ∅; факты
  VIS-194.13 выше.
- `site_out/vis26-13-shots/slide-{00,01,07,17,18}-{light,dark}.png` — 10 снимков (1280×900): титул, слайд с
  fragment-тезисами, слайд «Байесовский A/B-тест» (dark), «Сравнение…», «Заключение». На снимках — стандарт VIS-22
  (заголовок-вывод, тело 32px, футер-секция, точки 19, «N / 19»), обе темы; скриншоты ignored.
- Чтение 13: digest `1e592f73…e10b` (80 видимых ячеек), 22 слайда, TOC 23 пункта — равны базе `548e5108`.

## 4. Известные красные (не новые, не чинились)

- `test_VIS09f::test_inv_vis134_boundary_task_diff_and_frozen_corpus` — был красным до пакета (site/build_site.py после
  README-PR и nb12); в списке «изменённые замороженные f2 пути» добавился nb13 — узел остаётся в том же пре-существующем
  красном статусе.
- `test_VIS09e` самостраж `_VIS09C_ALLOWED_FNS`: `var:VIS26_12_BASE` (добавлен пакетом 12, в allowlist не внесён) —
  пре-существующий, не трогался.
- `test_VIS18::test_vis158_diff_within_spec_and_required_paths` — читает dirty `git diff`; зелёный после коммита (в VIS-18
  коммиты не входят).
- docker-тесты из `.venv-tests`, `test_VIS22::vis181`, `test_VIS25::vis191`, `test_VIS28::vis199_l02_cell36_dom` и детектор —
  не запускались/не чинились (пре-существующие, список формана).

## 5. Не ослаблено

- Тест содержит все детекторы-мутанты (in-memory): VIS-193.13 — пропажи слайдов, переименования, ATX, метки служебной/
  особой, снятие метки, перестановка; VIS-194.13 — число/пункт/6 пунктов/ATX/метка/сдвиг/ид + браузерные (fill, сжатие,
  overflow); VIS-195.13 — sha тезиса/записи слоя, INSERTED_CELL_IDS, notebook_sha256/cache_key, ревизии ADR;
  VIS-196.13 — границы, assert'ы не уменьшены (число `assert` в каждом узле ≥ базы `548e5108`), мутант покрытия мастера.
- Счётчики и литералы только пересчитаны по факту; инварианты VIS-1…208 не ослаблены; новых «не-детекторовых» тестов
  без инварианта нет.
