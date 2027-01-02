# L02-02c — отчёт кодера

**Спека:** `specs/L02-02c.md` v1.1 · **База:** `ced33029` (принятый b), ветка `l02-02`, worktree `.course-tools/work/l02-02`.
Только HTC; main/Teacher/student/Lectoria не менялись (синхронизация/merge — в L02-02z). Push не выполнялся.

## Что восстановлено (23 markdown-ячейки по id)

Источник — `06d750a3` (old blob), цели проверены по sha256 из таблицы §2:
`j6qO7TW6mdP_` (`f4961e4d…0885`, 464), `L1I-ZjVVpJYB` (`873525ef…515a`, 561), `uXne4pn7mQgA` (`39f01a79…1abb`, 740), `uXne4pn7mQgA-2` (`cb5d28f8…5941`, 882), `uXne4pn7mQgA-3` (`7478debb…8f89`, 833), `c6` (`334dc16d…f6df`, 2139), `5RScBctTpGLQ` (`a177ac76…22ba`, 2637), `7F9zZYycm_wV` (`c4651963…48e3`, 4379, curated), `OUs12ravYdAN` (`b5a88cdd…096`→`b5a88cddcef6892c0f0f4c7aa501780ab00fe3ff1b171b5d2bca5898bd5b7096`, 8795), `noTrRxbrvB5m` (`6c143b4f…0567`, 4560), `PPGmHecq2ujp` (`24e30f5e…eba0`, 4899, curated), `ZM2mdk8vdkwn` (`8f5f3196…66bf`, 859), `pirTWcjvYxbI` (`468b2337…5665`, 959), `8Q3UXQ3dYxbI` (`5d1273f5…72b4`, 1407), `zwKFHQQhYxbI` (`8e9cb2a4…6082`, 1254), `eVpXBJeJUTah` (`0991e0d9…c103`, 1489), `ufMjpO1KZzcX` (`c180f9ae…76bc`, 672), `h9HGaM6VZ9IX` (`b7a2ae73…2226`, 2636), `owmHK_duKiwG` (`ab6be6eb…00ca`, 2338), `64r9LoXmaoBf` (`35e95283…1ada`, 1598), `FvaAS43xez2e` (`afca4f06…9c14`, 1199), `o9S61L8YUv5X` (`3d11fbbc…3c06`, 794), `oCHWuHYIUzqg` (`a10f2273…0b35b`, 916). Новые индексы после b: [2],[4],[5],[6],[7],[8],[9],[10],[25],[28],[46],[51],[54],[55],[56],[57],[62],[63],[64],[65],[73],[74],[82].
- **[10] `7F9zZYycm_wV` (curated):** old с ровно одной заменой `"среднем эффекте" лечения` → `"среднем эффекте" воздействия`; в тексте нет `лечения/холестерин/пациент/лекарств/болезн`.
- **[46] `PPGmHecq2ujp` (curated):** old с заменой `ориентир (см. практику П1, позже в курсе). Насколько` → `ориентир. Насколько`; внешняя habr-ссылка `https://habr.com/ru/companies/lamoda/articles/707816/` и `707816` сохранены; `П1/позже в курсе/занятие/практику` в [46] отсутствуют.
- **Оставлены текущими (10):** `v3-02-ztest` [59], `v3-02-ttests` [67], `77q5NTfHezr2` [72], `v3-02-chi2` [76], `o4XW0S6Kf58G` [80], `9ts1c0vxgEpu` [81], `v3-02-mw` [84], `c77` [87], `HXdp-KImUzvw` [90], `v3-02-bootstrap` [92] — source/боксы равны принятому b, не старые короткие.
- Остальные 94 ячейки, metadata/id/type/order/outputs/execution_count всех 127 — без изменений; [17]/[31]/[32]/[18]/[22]/[33]/[42]/[48]/[97] и [68] (отсутствует) не тронуты; 23 code, 2 интерактива, 14 боксов, 21 code-block, **34 katex**, 5 таблиц, overflow только cell-32, 127 cells, 29 slides, TOC 34 — как b.

## Реестры

- **`tests/l0201_registry.json`** — 127 cells; source_sha фактические; относительно b изменены ровно 23 id §2 (target sha); metadata_sha/notebook_meta без изменений; `ported_outputs={}`.
- **`tests/p106_registry.json` (l02)** — `changed` = **54** (из 75 после b; 21 old-verbatim вернулась к `before_sha256`, [10] и [46] остаются changed=true; остальные changed как в b): `[1,10,12,13,16,17,18,19,21,22,23,30,32,35,37,38,40,42,44,46,47,48,49,58,59,66,67,72,75,76,80,81,83,84,86,87,90,91,92,93,97,98,100,101,102,104,107,109,111,113,115,120,121,124]`. `after_cells=127`, `only_removed=46`, `before_cells=173`, `slideshow_before=64`, `slideshow_after=0`, `slideshow_nononly=19`, `vis_ids`/`ids_after` 127 те же; `cells` 127 (sha фактические, before_sha/id/type по id из 06d750a3); `reading`: 1752/502, l02 127/29, visible_sha `a363fd1b…8299` пересчитан, slides_sha `ce4115b4…6821` фактически равен b; `numcheck_before["02"]` — фактический пересчёт **13 ключей**: возвращены `OUs12ravYdAN: ["90"]` и `PPGmHecq2ujp: ["2.2","707816"]`, остальные 11 без изменений, `PsZii5EdGQID` отсутствует.

## Тесты и адаптация

- `tests/test_L02_01a…h.py` — `01` structure/`02` texts/`03` registries адаптированы кумулятивно к c: 127 cells vs base c; source изменён ровно у 23 восстановленных; generic target check 23 sha + kept-current 10 равны base c, прочие равны base c; реестры 127/54/13, numcheck 13, mutations; [17]=b target, [68] отсутствует; protected/refs/[33]/боксы/headless не ослаблены. TARGETS/негативы слоёв a–h заменены на актуальные (old-тексты/curated) — устаревшие «сокращённые» запреты сняты только там, где они больше не действуют; kept-current [59,67,72,76,80,81,84,87,90,92] сохранены.
- `tests/test_L02_02a.py` — переписан под c: TECH8 в новых индексах `[1,35,66,75,83,91,111,124]` равны base c, запреты ADR/ENV/VIS/SEED_B12A сохранены; 127/29; Q17 alias.
- `tests/test_L02_02b.py` — структура базы b: изменены [17] + 23 восстановленных; реестры 54/13; TOC/headless/границы; kept-current.
- **Новый `tests/test_L02_02c.py`** — INV-L02-02C-01…05: точные 23 target (old verbatim/curated), kept-current, структура vs base c, реестры/numcheck 13, build/headless/восстановленные тексты, границы.
- `tests/test_ENV01.py` не менялся: regex L02-02.* уже покрывают c (specs/reports/test_L02_02*); `tests/test_P1_05_lecture.py`, `P1_07_lecture.py`, `test_AI_core_untouched.py`, `test_P1_09_tools.py`, `test_Q17.py`, `test_B12a.py` и др. в c не менялись.

## Проверки

Все прогоны — TEMP/TMP/TMPDIR в `site_out/L02-02c/tmp`; AI-core — короткий subst-basetemp + `core.longpaths`.

| Команда | rc | Результат |
|---|---:|---|
| `python site/build_site.py` | 0 | `env: lessons 24, slides 502`; l02.json 127/29 |
| `python env/build.py --check` | 0 | 24/24 ok |
| `pytest L02_02c + L02_02b + L02_02a + L02_01a…h -q` | см. финальный лог | ожидается 56 passed |
| P1_04/05/07_lecture | см. финальный лог | 11 passed |
| P1-стражи / AI-core / P1_06 / Q-group / ENV01 | см. финальный лог | baseline main, без новых падений |

## Замечания

- Структура, слайды, боксы, TOC и outputs не менялись относительно b; изменились только source 23 markdown-ячеек (и, как следствие, registries/visible_sha).
- Синхронизация и merge — в L02-02z; слой не влит в main/Teacher/student.




## Решение оркестратора по overflow (спека v1.2)

Восстановленный [46] остаётся old-verbatim (sha `24e30f5e…eba0`); прямое требование заказчика 5.8 имеет приоритет над STYLE-01 ST-12. Ожидаемый overflow-baseline в c — ровно **`{cell-32 (955/874), cell-46 (994/906)}`** при headless 1258×802; тесты `test_L02_01a…h`, `test_L02_02a`, `test_L02_02b`, `test_L02_02c` проверяют точный список и точные scrollWidth/clientWidth, без ослабления до contains/≥1.

## Финальные результаты

| Команда | rc | Результат |
|---|---:|---|
| `python site/build_site.py` | 0 | `env: lessons 24, slides 502`; l02.json 127/29 |
| `python env/build.py --check` | 0 | 24/24 ok |
| `pytest L02_02c + L02_02b + L02_02a + L02_01a…h -q` | 0 | **56 passed** (38.66 с) |
| `pytest P1_04/05/07_lecture -q` | 0 | **11 passed** (0.51 с); L02+P1 = 67 |
| P1-стражи (6 файлов) | 1 | 35 passed, 1 failed — `P1_07_teacher::test_i2_refs_table…` (baseline main b9eccc08, 17.66 с) |
| `test_AI_core_untouched.py --basetemp=…` (`core.longpaths`) | 1 | **16 passed, 1 failed** — `test_inv_1_core_bytes_equal_base` (baseline main, 4.91 с) |
| `test_P1_06 -q -m "not slow and not aggregator"` | 1 | 12 passed, 4 failed — baseline main b9eccc08 (cells_registry 03, reading_model l03, p106_p105_refs, practices_untouched; 8.61 с) |
| `test_Q17::test_q17_cells_on_head_equal_q17_rev` | 0 | **1 passed** (6.18 с) |
| `test_ENV01 -q -k diff_within_whitelist` | 1 | только давний F7 `.github/workflows/publish_versions.yml` |

**Headless:** DOM `.cell`=124, 14 боксов `cell-19,23,40,44,49,59,67,76,84,87,92,98,102,113`, 21 `details.code-block`, 34 `.katex-display`, overflow ровно `cell-32` (955/874) и `cell-46` (994/906), 5 таблиц, 2 `.cell-interactive`, frames/ranges=0, TOC 34; восстановленные тексты видны, kept-current [59,67,72,76,80,81,84,87,90,92] — текущие боксы; старые сокращённые фразы/дубли/медицина/внутренние ссылки не вернулись.
