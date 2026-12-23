# Кодер · VIS-26, пакет 10 — лекция 10 «Futility-анализ»

**База:** `main`, HEAD `aed606c3`. **Спека:** [specs/VIS-26-10.md](../specs/VIS-26-10.md).
**Роль:** кодер (в этой сессии роли архитектора/кодера/тестера/ревьюера исполнены одним агентом без под-агентов).

## 1. Что сделано

### 1.1 Ноутбук 10

`1. Дизайн и анализ экспериментов/10. Futility-анализ/lecture.ipynb` — только аддитивные изменения (JSON-модель, `indent=1`, `ensure_ascii=False`, `\n` — формат файла сохранён, round-trip побайтный):

- существующие **72** ячейки байт-в-байт (source/outputs/execution_count/id/прочие metadata), кроме аддитивного
  `metadata.slideshow = {"slide_type": "slide"}` у **11** ячеек: `md-000` (титул), `md-001`, `md-004`,
  `KxeDEYOiFFG0`, `md-018`, `md-026`, `md-032`, `md-heatmap-intro`, `md-powerloss-intro`, `ddce9e4c`, `2b4affdb`;
- вставлено **14 новых markdown-ячеек** `vis26-10-*` (только slides-only: `metadata.slideshow = {"slide_type": ..., "only": true}`,
  без top-level `id`, без ATX): 5 `slide` (`vis26-10-zb`, `vis26-10-cp`, `vis26-10-ppos`, `vis26-10-when`,
  `vis26-10-passed`) + 9 `fragment` (`task`, `framework`, `beta`, `errors`, `methods`, `asn`, `powerloss`, `practice`,
  `summary`) — дословно по §4.2 спеки;
- якоря: `task` после `md-004`; `framework` после `KxeDEYOiFFG0`; `zb` после `md-005`; `cp` после `md-008`;
  `ppos` после `md-016`; `beta` после `md-018`; `errors` после `md-026`; `methods` после `md-032`; `asn` после
  `md-heatmap-intro`; `powerloss` после `md-powerloss-intro`; `practice` после `md-031`; `summary` после `2b4affdb`;
  `when` после `vis26-10-practice`; `passed` после `md-037`; `l10-sources` остаётся последней, `vis26-10-passed` —
  предпоследней (`md-037` — третья с конца).

Итог: 72 → **86** ячеек; меток 0 → **25** (16 slide + 9 fragment); slides-only **14**; deck 25 auto/draft →
**16** marked/draft=false (**2 title + 14 text + 0 columns + 0 hero**); 8 уникальных `section`; фрагментов 9;
`figures == 0` на всех слайдах; `layout_error` нет. Чтение 10 не меняется: **25** слайдов, TOC **26** пунктов
(H1 1 + H2 9 + H3 9 + H4 7; блоков H2/H3 **18** = 15 требуемых + 3 служ.: «Библиотеки» i=2, «Функция: решение о
futility по своему логу» i=23, «Источники» i=71), digest чтения
`4ee60ea218ca26616bc97f4ebc0d3db1db162de5386770995dd42ea373ba34b6` (72 видимых ячейки) совпадает с базой.
Групп ENV-06 — 8 (индексы сдвинуты вставками: g5 [40..44], g6 [50,51], g7 [54,55], g8 [60,61,62]).

### 1.2 Перевыгонка l10 (Docker, системный Python 3.13)

`TEMP=C:\v2610t`, `PYTHONUTF8=1`, `python figures/build.py --lesson 10` → `figures: 3 light + 3 dark`,
`interact: ok 3 (60 кадров)`, `l10: 3 figures`; `--verify` → OK.

Дифф манифеста `figures/l10/manifest.json`: только `notebook_sha256`, `cache_key`, `interact` (тайминги).
- `notebook_sha256` 10: `2a1a24bdd9269c1b56ea66790a2273af40b92481c5651fc9da3fd0da0b416d24` →
  **`18f29d346d707599f268f9cbcd0e2f8a35f957b07cc36c0e0120504639cee939`**;
- `cache_key` 10: `440f213561994a0f5480a9eb7bf29788d4fee95e93c67cdfe2e501e36ea64e73` →
  **`bf1b3d2d1a0e16f647375a956b5a484d1d1d19f2c2c4d5c5a174fd712a9a7fb7`**;
- `figures` (3 записи `l10-recursion-steps`, имена/sha) и `_strip_t(interact)` (3 набора, 60 plotly-кадров + 3 ref)
  равны базе; `tool_sha256` `732dc7b6…1458`, `requirements_sha256` `cc94c7c2…c008`, `docker_image_id`
  `sha256:b42878a2…e905` — прежние; все 6 static-файлов, 60 plotly-кадров + 3 ref, `numbers.md`,
  `reports/viz-figures.json` (`2e74d426…e9f7`), baseline (`b4bd6b8c…07f`), preview (`c1191e8b…4a51`) — байт-в-байт
  `aed606c3`; fingerprint `e65132cd…dc6e`, `preview_problems == []`. VIS-23 (`l10-recursion-steps`, aspect 3.0133,
  `aspect_non_d3.static == 140`) не задет.

### 1.3 Тесты, слой, ADR, README

- новый `tests/test_VIS26_10.py` — VIS-193.10…196.10 (покрытие 15/15, тексты/композиция/числа/манифест, Chrome-замер,
  производство/слой, границы/неослабление, детекторы-мутанты);
- `tests/test_VIS26.py` — `VIS26_DONE['10']='VIS-26'`, `'10'` убран из `VIS26_DEBT` (**7 лекций / 101 блок**),
  факты 10 (18/15/TOC 26/16 слайдов/86 ячеек), `heroes['10']==[]`, ADR 27/20, keys 9, 129/165, детекторы 10;
- `tests/test_AI_core_untouched.py` — слой VIS-26: +11 marks и +14 new у 10, keys 9, 129/165, допуск
  `CORE_KEYS | {'16','09','10'}`, guard/negative-детекторы 10; `_pinned_vis30_layer_errors` — 129/165;
- `tests/test_VIS30.py` — `ONLY['10']=14`, `MARKS['10']=25`, корпус 512/**493**/**1981**/**394**/**210**,
  layouts **142/306/26/19**, героев 19, DONE 10, DEBT 101/7, слой 129/165, ADR 27/20, `want_lec` +10,
  цикл «остальные — only нет» исключает 10;
- `tests/test_VIS09b/c/f.py` — 10 переведён в marked в списках пилотов; VIS-130 пересчитан по факту:
  stream 110 (−7), execute_result text/plain 58 (−3), только text/plain 1, HTML 93/57 (−2/−2), `stream_l10 == []`;
- `tests/test_VIS11.py` — текущие факты D3.1/D8 — пакет 10, история ревизий 27, старые пакеты — исторические;
- `tests/test_VIS26_01/16/03/04/05/06/07/09.py` — точечные ре-бейзлайны (keys, 129/165, ADR 27/20, DEBT 101,
  whitelist/REBASE + пакет 10, changed_lec 07/09 + nb10);
- `tests/test_VIS08a.py` — VIS-99: 10 в key-ветке, 25 меток (16 slide + 9 fragment), 14 only, детекторы 10;
- `tests/test_VIS16/17/18/19/20/21/22/23/24/25/27/28.py` — факты корпуса (493, 1981, layouts 142/306/26/19),
  ADR-ревизии 27/20, история 27, VIS-27: факты VIS-130 (110/58/1, 93/57), `stream_l10 == []`, changed_fig +l10;
  `test_VIS18` — 493, история 27, allowlist-обновления не понадобились (дифф VIS-18 — только коммиты VIS-18;
  проверка рабочего дерева зелёная после коммита);
- ADR: 0047 рев. **27** (D8-абзац пакета 10, история 27, шапка/инварианты), 0034 рев. **20** (пункт 23, текущий
  блок D3.1 пакета 10, прежний — исторический), 0048 — подраздел «VIS-26, пакет 10», 0049 — дополнение;
- `tests/README.md` — раздел «VIS-26, пакет 10 (лекция 10)»;
- отчёты `reports/{coder,tester,reviewer}-VIS-26-10.md`, `reports/cycles/VIS-26-10-round-1.json`.
- дополнительно при прогоне каскада: `test_VIS25.py` (only 210), `test_VIS27.py` (l10: 25/16, 86 ячеек, проекция и
  VIS-17-слой после снятия VIS-26-слоя, токены VIS09f 110/58/1/93/57, changed_fig без дубля l10-manifest),
  `test_VIS29.py` (оракул outputs l10-recursion-steps ищется по id, а не по индексу 33; ветка ignored
  run-outputs.json — по cell_id), `test_VIS23.py` (l10[13] — text после пересборки; VIS-23-слой после снятия
  VIS-26-слоя), `test_VIS21/24` (манифест l10 перевыгнан штатно; whitelist + ноутбук 10/манифест), `test_VIS17`
  (слайд 13 — text; VIS-17-слой после снятия VIS-26-слоя). Ignored `figures/l10/run-outputs.json`,
  пересозданный перевыгонкой, удалён (VIS-23 его удаляла; чистый клон и тесты VIS-27/29 работают по статическому
  оракулу).

### 1.4 Chrome-замер 10 (1280×900, 16 слайдов)

`_page_contract_problems == []`; layouts **title 2 / text 14 / hero 0**; over = ∅;
`SHRUNK_OK_10 == {}` (body 32px / title 48px на всех); `FILL_DEBT_10 = {2, 3, 4, 5, 6, 7, 9, 10, 11, 13, 14, 15}`
(12 не-title слайдов с fill < 0,5; порог `fill.min_ratio = 0,5` не понижен), min fill **0.297** (слайд 2);
`minNonScript = 20`, `bodyClientWidth = 1824`, dots 16, «N / 16», `blockText == section`; пилотные реестры 02/16
не расширены. Факты: `site_out/vis26-10-shots/tester-browser-facts.json`; скриншоты слайдов 2, 9, 14 в light+dark —
`site_out/vis26-10-shots/l10-{02,09,14}-{light,dark}.png` (ignored).

## 2. Границы

Тронуты только: ноутбук 10, `figures/l10/manifest.json`, спека/тест/отчёты пакета 10, тесты каскада, ADR
0034/0047/0048/0049, `tests/README.md`. Ноутбуки других занятий и практики не менялись; `course_viz`, `env`,
`design`, `site`, `data`, `figures/runner.py|build.py|restyle*|palette.py`, чужие фигуры/манифесты, бэклог/PROGRESS —
не тронуты. `allowlist_registry.py`/`test_ENV01.py` (506 строк) не менялись. Полный набор, Docker-тесты,
`test_VIZ_figures -m slow` не запускались.
