# Тестер · VIS-26, пакет 08 — лекция 08 «Графическое тестирование»

**База:** `main`, HEAD `e4bb582a`. **Спека:** [specs/VIS-26-08.md](../specs/VIS-26-08.md).
**Тест:** [tests/test_VIS26_08.py](../tests/test_VIS26_08.py) — VIS-193.08…VIS-196.08.
**Роль:** тестер (один агент в сессии, без под-агентов).

## 1. Что проверено

| Инвариант | Проверка | Лог |
|---|---|---|
| VIS-193.08 | TOC 45 пунктов (H1 1 + H2 9 + H3 21 + H4 14; 30 блоков = 28 требуемых + 2 служ.: i=1 «Библиотеки и реализация алгоритма», i=163 «Источники»); матрица §2; 28/28; `COVER_SLIDES`; 32 слайда marked/draft=false; 9 уникальных секций; состав `CARDS`; служебные/H3-шапки/code/фигурные не в колоде; детекторы (пропажа слайдов 12/20/31 мастером и всех слайдов пакетно, переименование title/section, ATX → TOC 31, лишние метки служебной/шапки, снятие меток, перестановка `vis26-08-conclusion`) | `tests/test_VIS26_08.py::test_vis193_08_coverage_and_deck` — passed |
| VIS-194.08 | 164 ячейки/164 id; 39 меток (32 slide + 7 fragment; 9 существующих + 30 новых md); 32 слайда == §3 (`TITLES/LAYOUTS/SECTIONS/TC/FRAGMENTS/FIGS/CARDS`, hero `[]`); 30 тезисов == §4 дословно (sha/tc/bold-лид/пункты 4–5/без ATX/якорь after); NUM_SOURCES 47 токенов подтверждены базовыми ячейками, лишних нет; манифест l08: 17 figures / 2 interact, `figures`/имена/sha == PKG_BASE, `_strip_t(interact)` == base; 34 static-файла + 11 SVG-кадров + 2 ref + `numbers.md` + report + baseline + preview — байт-в-байт; детекторы (подмена числа/тезиса, удаление пункта, 6 пунктов, ATX, лишняя/снятая метка, сдвиг якоря, подмена id) | `test_194_08_texts_composition_figures` — passed |
| VIS-194.08 (Chrome) | 32 слайда 1280×900: `_page_contract_problems == []`; layouts title 2 / text 30 / hero 0; `FILL_DEBT_08 = {7,9,11,15,16,17,21,23,24,31}` (порог 0.5 не понижен), min 0.420 (слайд 9); `SHRUNK_OK_08 = {}` (авто-ужатия нет: body 32px / title 48px); minNonScript 20; bodyClientWidth 1824; dots 32; «N / 32»; `blockText == section`; пилотные реестры 02/16 не расширены; детекторы (рост долга, новое сжатие, overflow) | `test_vis194_08_browser_fill_overflow` — passed (см. отчёт `site_out/vis26-08-shots/tester-browser-facts.json`, ignored) |
| VIS-195.08 | 164 ячейки; метки 39 (карта §5); слой VIS-26: keys 15 (`01,16,03,04,05,06,07,08,09,10,12,13,14,15`), cells {}, marks 175, new 256, INSERTED_CELL_IDS ⊇ новые id; `_pinned_vis26_layer_errors == []`; `_pinned_vis26_new_cell_errors('t','08', nb, ...) == []`; счётчики старших слоёв (VIS25 0/16/22, VIS30 24/24/23, VIS07 8, VIS09C 39, VIS09F 19+2, VIS08A 46+4+18, VIS20 14+9, VIS22 12, VIS17 1) прежние; манифест l08 свежий (`_verify_lesson == []`, `notebook_sha256 == sha(nb) == c31b2dd0…5c93b`, `cache_key == b290f0d…2de36`, `tool_sha256 == 732dc7…1458`, requirements/docker прежние, `figures` == базе, `_strip_t(interact)` == базе); отчёт 212/206/6/35/400/25/1262, aspect 140/375, fingerprint `e65132cd…dc6e`; ADR 0047 рев. 32, 0034 рев. 25, 0048 «VIS-26, пакет 08», 0049 дополнение; allowlist 506; tests/README обновлён; детекторы (подмена sha тезиса/записи слоя/манифеста/ревизии, удаление id) | `test_vis195_08_production` — passed |
| VIS-196.08 | дифф от PKG_BASE ⊆ разрешённые пути §8; другие ноутбуки и практики не тронуты; 134 существующие ячейки 08: `cell_type/source/outputs/execution_count/id` байт-в-байт, `metadata` байт-в-байт кроме `slideshow` у 9 (все slide), прочих меток нет; 30 новых md — ровно `{cell_type, metadata{id, slideshow}, source}` без top-level id; `l08-sources` последняя; TOC 45 пунктов / 30 блоков, чтение 45; `figures/l08/` — только manifest.json; замороженные области не тронуты; assert'ы ре-бейзлайн-узлов не уменьшены; слой и мастер не ослаблены; детектор — пропажа покрытия «Исследование ATMOSPHERE» ловится | `test_vis196_08_boundaries` — passed |

## 2. Ключевые машинные факты 08

- Чтение 08: **45** слайдов, **134** видимых ячейки, digest
  `5940244432bb6eb259d70f2d18f55a9293282cb208113a26247ba3debdd5ec4b` = базе `e4bb582a`.
- TOC 08: **45** пунктов; блоков H2/H3 **30** = **28** требуемых + **2** служебных
  («Библиотеки и реализация алгоритма» i=1, «Источники» i=163); H1 1 + H2 9 + H3 21 + H4 14.
- Колода 08: **32** слайда (`marked`, `draft=false`): **2 title + 30 text + 0 columns + 0 hero**;
  **9** уникальных `section` (H1 + 8 H2); фрагментов **7**; `figures == 0` на всех слайдах, `layout_error` нет.
- Ячеек 08: **164** (144 md + 20 code); id **164**; меток **39** (32 slide + 7 fragment); slides-only **30**;
  новых md **30** (23 slide + 7 fragment); алиасы не нужны.
- Слой VIS-26: keys **15**, marks **175** (+9), new **256** (+30), cells {}; пересечение с `ADR_CORE` —
  `{'03','07','12','15'}`; 08 — CORE_KEY, не ADR_CORE.
- Корпус: чтение **512**, колода **491**, ячеек **2072**, меток **531**, slides-only **301**,
  layouts **122/342/8/19**, героев **19**.
- `VIS26_DONE` — **15** лекций (+08), `VIS26_DEBT` — **2** лекции / **30** блоков (11: 6, 17: 24).
- Манифест l08: `notebook_sha256 = c31b2dd0f6c5efd20310bf448f65624d3e55d7834827d01ec91bca152b25c93b`,
  `cache_key = b290f0d33e257b4705b7da04f260660298f34d33c707d892dfba7d312862de36`,
  `figures = 17`, `interact = 2`; изменились только `notebook_sha256`, `cache_key`, тайминги interact;
  остальные файлы/отчёт/baseline/preview — байт-в-байт `e4bb582a`.
- Chrome 1280×900: 32 слайда, `over = ∅`; `FILL_DEBT_08 = {7,9,11,15,16,17,21,23,24,31}` (min 0.420, слайд 9);
  `SHRUNK_OK_08 = {}` (body 32px / title 48px); minNonScript 20; bodyClientWidth 1824; dots 32; «N / 32».
- ADR: 0047 рев. **32**, 0034 рев. **25**; allowlist **506** без изм.

## 3. Команды и логи

- `.venv-tests\Scripts\python.exe -m pytest tests/test_VIS26_08.py -q -p no:cacheprovider` → **5 passed**.
- `... pytest tests/test_VIS26_01.py … tests/test_VIS26_15.py tests/test_VIS26_08.py -q -m "not slow and not aggregator"` →
  **70 passed** (все 14 файлов пакетов + мастер).
- `... pytest tests/test_AI_core_untouched.py -q -k "vis26 or vis30 or vis25 or vis09"` (TEMP=`C:\v2608t`) → **6 passed**.
- `... pytest tests/test_VIS09b.py tests/test_VIS09c.py tests/test_VIS09f.py tests/test_VIS11.py tests/test_VIS13.py tests/test_VIS16.py tests/test_VIS17.py tests/test_VIS18.py tests/test_VIS21.py tests/test_VIS23.py tests/test_VIS24.py tests/test_VIS27.py tests/test_VIS08a.py tests/test_VIS29.py -q -m "not slow and not aggregator"`:
  после каскадных правок — см. §4 (итоговый прогон батча 2: **28 passed**, 103 deselected; остальные узлы батча 3 — ниже).
- `... pytest tests/test_VIS08a.py tests/test_VIS19.py tests/test_VIS20.py tests/test_VIS21.py tests/test_VIS22.py tests/test_VIS23.py tests/test_VIS24.py tests/test_VIS25.py tests/test_VIS28.py tests/test_VIS29.py tests/test_ENV06.py tests/test_ENV40.py tests/test_ENV67.py tests/test_ENV31.py tests/test_ENV33.py tests/test_ENV57c.py tests/test_VIS30.py tests/test_VIS18.py -q -m "not slow and not aggregator"` (известные пре-существующие красные исключены/отмечены) — см. §4.
- Сборка `SITE_BUILD_DIR=site_out/vis26-08-build .venv-site\Scripts\python.exe site/build_site.py` — rc 0,
  `env: lessons 24, slides 512`.

## 4. Статусы прогонов после правок

- Пакетные тесты: **все зелёные** (70 passed, включая мастер).
- AI core guards: **6 passed**.
- Батч 2 (VIS09b/c/f, VIS11/16/17/21/27 targeted): **28 passed, 1 failed** — `test_VIS21::test_vis176_boundaries_only_vis21_paths`
  (ожидал неизменность числа ячеек l08); исправлено: для 08 проверяется сохранность source VIS-21 `gen105`
  (`CELL_SHA`) и пропуск сравнения числа ячеек (l08 добавил 30 md-ячеек); повторный прогон — см. батч 3/финальный.
- Известные пре-существующие красные (не чинились): `test_VIS09f::test_inv_vis134…` (site/build_site.py после
  README-PR), `test_VIS09e` self-guard `var:VIS26_12_BASE`, docker-тесты из `.venv-tests` (включая
  `test_VIS08a::test_inv_vis95_build_verify`), браузерные узлы `test_VIS22::test_vis181_browser_figures_and_screenshots`
  и `test_VIS25::test_vis191_freshness_and_browser`, `test_VIS28::test_vis199_l02_cell36_dom` и детектор.
- `test_VIS18::test_vis158_diff_within_spec_and_required_paths` проверяет «грязный» рабочий дифф;
  после коммита пакета проходит (коммит темы «VIS-26: …» не входит в набор VIS-18).

## 5. Не ослаблено

- Инварианты VIS-193…196 и манеры детекторов сохранены; ни один assert не удалён (в ре-бейзлайн-узлах число
  вхождений `assert` не уменьшилось).
- Храповики корпуса/слоёв/ADR обновлены только по факту: 504→491, 2042→2072, 492→531, 271→301, layouts
  130/342/13/19→122/342/8/19, marks 166→175, new 226→256, ADR 31/24→32/25, DONE 14→15, DEBT 3/58→2/30.
- VIS-130: 90→88 stream-слайдов, 43→35 er text/plain, 67→59 / 42→34 HTML-слайдов — ровно вклад l08
  (auto-колода 45→marked 32 без code-ячеек: 2 stream-слайда, 8 er text/plain-слайдов, 8 HTML-выводов на 8 слайдах);
  `stream_l08 == []`; `stream_l15 == []` сохранён.
- VIS-133/листовые проверки hero-кегля: l08[18] больше не фигурный слайд (marked-колода без фигур); проверка
  низкого кегля в фактическом слоте перенесена на фактический text-слайд `l01[3]` (`nXpHz8_18cXK`, aspect 1.4672,
  min_font 13.026, slot 820.93, font×slot/900 = 11.88 < 20; по полному слоту 1824 — 26.4 ≥ 20). Синтетика и
  остальные герои не изменились (19 героев).
- VIS-21 `gen105` source и 14 SVG-кадров не тронуты; `test_VIS21.py` проверяет сохранность `CELL_SHA` для 08;
  VIS-16/VIS-17 фигуры и aspect/min_font не менялись.

## 6. Скриншоты (Chrome headless 1280×900)

`site_out/vis26-08-shots/` (ignored): `deck-slide-01-light/dark.png`, `deck-slide-09-light/dark.png`,
`deck-slide-20-light/dark.png`, `reading-l08-light.png`; факты — `tester-browser-facts.json`.
Визуально: светлая и тёмная темы, заголовок/секция/футер на месте, переполнений нет; слайд 20 «Приложение» —
собственная H2-ячейка без дублирования (дублирующий fragment удалён до финала).
