# Кодер · VIS-26, пакет 11 — лекция 11 «Switchback тестирование»

**База:** `main`, HEAD `79797bbb`. **Спека:** [specs/VIS-26-11.md](../specs/VIS-26-11.md).
**Роль:** кодер (архитектор/кодер/тестер/ревьюер этой сессии — один агент, без под-агентов).

## 1. Что сделано

### 1.1 Ноутбук 11 (не ADR_CORE, не CORE_KEY — только метки и новые md)

`1. Дизайн и анализ экспериментов/11. Switchback тестирование/lecture.ipynb` — только аддитивные изменения
(JSON-модель, `indent=2`, `ensure_ascii=False`, LF; sha256
`94ed5c8394e733d95c76e1d1c4d939c08d73a1eae968051f3eacf1dc66a361ea`):

- существующие **37** ячеек байт-в-байт (source/outputs/execution_count/id/прочие metadata), кроме аддитивного
  `metadata.slideshow = {"slide_type": "slide"}` у **5** ячеек: `gen000` (H1-титул), `iMy4uI1mwdXQ` (H2 «Критика
  классического A/B-тестирования»), `9gug1LlDjK_J` (H2 «Концепция switchback-тестирования»), `WhPAE8k9V1jK`
  (H2 «Методология switchback»), `E0Dndu9SBZV4` (H2 «Реализация switchback»); source не менялся;
- вставлено **15 новых markdown-ячеек** `vis26-11-*` (только slides-only: `metadata.slideshow = {"slide_type": ...,
  "only": true}`, без top-level `id`, без ATX): 11 `slide` + 4 `fragment` — дословно по §4.2 спеки;
- якоря: каждая сразу после своего `after` (§4.1); `l11-sources` остаётся последней, `gen035` предпоследней.

Итог: 37 → **52** ячейки (44 md + 8 code); меток 0 → **20** (16 slide + 4 fragment); slides-only **15**;
deck 8 auto/draft → **16** marked/draft=false (**1 title + 15 text + 0 columns + 0 hero**); 5 уникальных `section`
(H1 + 4 H2); фрагментов 4; `figures == 0` на всех слайдах; `layout_error` нет. Чтение 11 не меняется: **8**
слайдов, TOC **9** пунктов (H1 1 + H2 6 + H3 2; блоков H2/H3 **8** = 6 требуемых + 2 служ.: «Библиотеки» i=1,
«Источники» i=51), digest чтения `91a09b481fb86760a9698f3d39998fd38773228765cce591ee4b021306f04c4e` (37 видимых
ячеек) совпадает с базой. Групп ENV-06 — 0.

### 1.2 Покрытие TOC (6/6)

| # | Блок | Слайд | Чем покрыт |
|---:|---|---:|---|
| 1 | Критика классического A/B-тестирования | 1–2 | `iMy4uI1mwdXQ` (`section`/`title`) + fragment `vis26-11-sutva` |
| 2 | Концепция switchback-тестирования | 3–5 | `9gug1LlDjK_J` + fragment `vis26-11-concept` |
| 3 | Эффективность теста | 5 | `title` нового md `vis26-11-window`; `BD614HN3IOzV` 2873 tc не в колоде |
| 4 | Методология switchback | 6–10 | `WhPAE8k9V1jK` + fragment `vis26-11-potential` |
| 5 | Реализация switchback | 11–15 | `E0Dndu9SBZV4` + fragment `vis26-11-sim` |
| 6 | Заключение | 15 | `title` нового md `vis26-11-conclusion`; `gen035` (ATX во 2-й строке) не в колоде |

Служебные `gen001`, `l11-sources`, особые `BD614HN3IOzV`, `gen035`, все 8 code-ячеек (включая 4 static и
interact `gen011`) в колоду не входят; алиасы не нужны. В колоде нет фигур и code-ячеек.

### 1.3 Слой, манифест, каскад

- `PINNED_EDITS_VIS26`: `VIS26_KEYS` + `'11'` (16); `cells == {}`; `marks` **180** (+5); `new` **271** (+15 md;
  всего 268 md + 3 code); `INSERTED_CELL_IDS` +15; пересечение с `ADR_CORE` — `{'03','07','12','15'}`.
- Перевыгонка l11 (Docker, системный Python 3.13, `TEMP=C:\v2611t`): меняются только `notebook_sha256`
  `68e17d3c…` → `94ed5c83…`, `cache_key` `652b8d5a…` → `568fe6bf…`, тайминги `interact` `gen011`
  (`t_first`/`t_frames`); `figures` (4 записи), имена/sha, 8 static-файлов, 15 SVG-кадров + 2 ref, `numbers.md`,
  отчёт/baseline/preview — байт-в-байт `79797bbb`. `--verify` — OK.
- Корпус: чтение **512**; колода **499**; ячеек **2087**; меток **551**; slides-only **316**;
  layouts **119/355/6/19**; героев **19**. `VIS26_DONE` 16 лекций; `VIS26_DEBT` **1/24** (только 17: 24).
- ADR: 0047 рев. 33, 0034 рев. 26, 0048 — подраздел «VIS-26, пакет 11», 0049 — дополнение. Allowlist 506 без изм.
- Каскад: master (`VIS26_DONE/DEBT`), `test_AI_core_untouched.py` (слой +5/+15), `test_VIS30.py` (корпус/слой),
  `test_VIS09b/c/f.py` (11 marked, stream_l11 == [], VIS-130: 87/33/55/32), `test_VIS136.py` (эталон переполнения
  l11[5] → l17[7]), `test_VIS11.py` (D3.1/D8/D3.1-факты), `test_VIS16/17/18/19/20/21/22/23/24/25/27/28/08a`,
  `test_ENV06/31/33/40/57c/67`, `_facts.py`, `tests/README.md` — только факты; инварианты и детекторы не ослаблены.

## 2. Проверки

- `tests/test_VIS26_11.py -q` — **5 passed** (два VIS-193/194, Chrome-замер, production, boundaries).
- Все `tests/test_VIS26*.py -q -m "not slow and not aggregator"` — см. отчёт тестера.
- `tests/test_AI_core_untouched.py -q -k "vis26 or vis30 or vis25 or vis09"` (TEMP=`C:\v2611t`) — **6 passed**.
- Сборка `SITE_BUILD_DIR=site_out/vis26-11-build python site/build_site.py` — rc 0; `env: lessons 24, slides 512`.
- Chrome 1280×900: 16 слайдов, `over = ∅`; `FILL_DEBT_11 = {1..15}` (min 0.195, слайд 13);
  `SHRUNK_OK_11 = {}` (авто-ужатия нет, body 32px / title 48px); minNonScript 20; bodyClientWidth 1824;
  dots 16; «N / 16»; `blockText == section`. Скриншоты слайдов 1, 2, 8, 13 в light+dark и чтения —
  `site_out/vis26-11-shots/`.
- Известные пре-существующие красные не трогались: `test_VIS09f::test_inv_vis134…`, `test_VIS09e` self-guard
  `var:VIS26_12_BASE`, docker-тесты из `.venv-tests`, браузерные узлы VIS22/VIS25,
  `test_VIS28::test_vis199_l02_cell36_dom` и детектор.

## 3. Файлы

Ноутбук 11, `figures/l11/manifest.json`, `specs/VIS-26-11.md`, `tests/test_VIS26_11.py`, `tests/test_VIS26.py`,
`tests/test_AI_core_untouched.py`, `tests/test_VIS30.py`, `tests/test_VIS18.py`,
`tests/test_VIS26_01/03/04/05/06/07/08/09/10/12/13/14/15/16.py`, `tests/test_VIS09b/c/f.py`,
`tests/test_VIS11/16/17/19/20/21/22/23/24/25/27/28.py`, `tests/test_VIS136.py`, `tests/README.md`,
`docs/decisions/0047/0034/0048/0049`, отчёты и цикл пакета 11.
