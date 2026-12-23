# Кодер · VIS-26, пакет 08 — лекция 08 «Графическое тестирование»

**База:** `main`, HEAD `e4bb582a`. **Спека:** [specs/VIS-26-08.md](../specs/VIS-26-08.md).
**Роль:** кодер (архитектор/кодер/тестер/ревьюер этой сессии — один агент, без под-агентов).

## 1. Что сделано

### 1.1 Ноутбук 08 (CORE_KEY, не ADR_CORE — только метки и новые md)

`1. Дизайн и анализ экспериментов/08. Графическое Тестирование/lecture.ipynb` — только аддитивные изменения
(JSON-модель, `indent=2`, `ensure_ascii=False`, `\n` — round-trip байтный; sha256
`c31b2dd0f6c5efd20310bf448f65624d3e55d7834827d01ec91bca152b25c93b`):

- существующие **134** ячейки байт-в-байт (source/outputs/execution_count/id/прочие metadata), кроме аддитивного
  `metadata.slideshow = {"slide_type": "slide"}` у **9** ячеек: `I-eB2nBw2Xok` (H1-титул) и 8 H2-шапок
  (`5ddP80s32Xom`, `dPJBcq5U2Xop`, `a-jWfhuE2Xou`, `zS-fWkCx2Xox`, `b10b-app0`, `F5ldzXtc2Xov`, `Ani7xOFMyaTs`,
  `yB7LYHH92Xow`); source не менялся; `gen105` (VIS-21) не тронут;
- вставлено **30 новых markdown-ячеек** `vis26-08-*` (только slides-only: `metadata.slideshow = {"slide_type": ...,
  "only": true}`, без top-level `id`, без ATX): 23 `slide` + 7 `fragment` — дословно по §4.2 спеки;
- якоря: каждая сразу после своего `after` (§4.1); `l08-sources` остаётся последней.

Итог: 134 → **164** ячейки (144 md + 20 code); меток 0 → **39** (32 slide + 7 fragment); slides-only **30**;
deck 45 auto/draft → **32** marked/draft=false (**2 title + 30 text + 0 columns + 0 hero**); 9 уникальных `section`
(H1 + 8 H2); фрагментов 7; `figures == 0` на всех слайдах; `layout_error` нет. Чтение 08 не меняется: **45**
слайдов, TOC **45** пунктов (H1 1 + H2 9 + H3 21 + H4 14; блоков H2/H3 **30** = 28 требуемых + 2 служ.:
«Библиотеки и реализация алгоритма» i=1, «Источники» i=163), digest чтения
`5940244432bb6eb259d70f2d18f55a9293282cb208113a26247ba3debdd5ec4b` (134 видимых ячейки) совпадает с базой.
Групп ENV-06 — 0.

### 1.2 Покрытие TOC (28/28)

| # | Блок | Слайд | Чем покрыт |
|---:|---|---:|---|
| 1 | Введение и напоминание базовых концепций | 1 | `5ddP80s32Xom` (`section`/`title`) + fragment `vis26-08-intro` |
| 2 | Краткое напоминание: FWER, FDR и классические поправки | 2 | `title` нового md `vis26-08-refresh` |
| 3 | Мотивация: от одного теста к сложному A/B-эксперименту | 3 | `title` нового md `vis26-08-motivation` |
| 4 | Формальный аппарат графического подхода | 4 | `dPJBcq5U2Xop` + fragment `vis26-08-formal` |
| 5 | Граф как математическая модель семейства гипотез | 5 | `vis26-08-graph` |
| 6 | Алгоритм последовательного тестирования | 6 | `vis26-08-algorithm` |
| 7 | Связь с замкнутой процедурой тестирования | 7 | `vis26-08-closed` |
| 8 | Детальный разбор ключевых примеров | 8 | `a-jWfhuE2Xou` + fragment `vis26-08-examples` |
| 9 | Поправка Бонферрони как вырожденный граф | 9 | `vis26-08-bonferroni` |
| 10 | Процедура Холма как граф | 10 | `vis26-08-holm` |
| 11 | Фиксированная последовательность | 11 | `vis26-08-fixed` |
| 12 | Гейткипинг для двух семейств | 12 | `vis26-08-gate` |
| 13 | Симуляция для A/B-теста | 14 | `vis26-08-sim` (доп. слайд 15 `vis26-08-ab-results`) |
| 14 | Сравнительный анализ и практические рекомендации | 16 | `zS-fWkCx2Xox` + fragment `vis26-08-practice` |
| 15 | Когда выбирать графический подход | 17 | `vis26-08-when` |
| 16 | Подводные камни и направления развития | 18 | `vis26-08-pitfalls` (доп. слайд 19 `vis26-08-conclusion`) |
| 17 | Приложение | 20 | `b10b-app0` (solo H2-ячейка, title; дублирующий fragment удалён) |
| 18 | Приложение А. Расширения для обобщённых метрик ошибок | 21 | `F5ldzXtc2Xov` + fragment `vis26-08-appendix-a` |
| 19 | Контроль k-FWER | 22 | `vis26-08-kfwer` |
| 20 | Контроль FDP и асимптотический контроль FDR | 23 | `vis26-08-fdp` |
| 21 | Приложение Б. Методологические расширения графического подхода | 24 | `Ani7xOFMyaTs` + fragment `vis26-08-appendix-b` |
| 22 | Запутанные графы (entangled graphs) | 25 | `vis26-08-entangled` |
| 23 | Групповые последовательные дизайны | 26 | `vis26-08-groupseq` |
| 24 | Взвешенные параметрические тесты | 27 | `vis26-08-parametric` |
| 25 | Приложение В. Примеры применения графических процедур в клинических исследованиях | 28 | `yB7LYHH92Xow` + fragment `vis26-08-appendix-c` |
| 26 | Фармакодинамическое исследование | 29 | `vis26-08-pd` |
| 27 | Исследование Pre-RELAX-AHF | 30 | `vis26-08-relax` |
| 28 | Исследование ATMOSPHERE | 31 | `vis26-08-atmosphere` |

Служебные `DDhG-0l9WcGc`, `l08-sources`, 20 H3-шапок и все 20 code-ячеек в колоду не входят; алиасы не нужны.
В колоде нет фигур и code-ячеек: 17 static + 2 interact остаются в чтении (старые фигуры имеют легенды в осях —
долг стиля; пакеты 12–15 показали текстовую колоду без фигур).

### 1.3 Слой, манифест, каскад

- `PINNED_EDITS_VIS26`: `VIS26_KEYS` + `'08'` (15); `cells == {}`; `marks` **166 → 175** (+9); `new` **226 → 256**
  (+30 md; всего 253 md + 3 code); `INSERTED_CELL_IDS` +30; пересечение с `ADR_CORE` — `{'03','07','12','15'}`;
  08 — CORE_KEY. `core_files_errors(08)` — `[]`.
- Перевыгонка l08 (Docker, системный Python 3.13, `TEMP=C:\v2608t`): меняются только `notebook_sha256`
  (`2e9ae331…2af1`), `cache_key` (`ce6a2531…d791`), тайминги двух `interact` (`gen069`, `gen105`); `figures`
  (17 записей), имена/sha, 11 SVG-кадров + 2 ref, `numbers.md`, отчёт/baseline/preview — байт-в-байт `e4bb582a`.
  `--verify` — OK.
- Корпус: чтение **512**; колода **491** (504−45+32); ячеек **2072**; меток **531**; slides-only **301**;
  layouts **122/342/8/19**; героев **19**. `VIS26_DONE` 15 лекций; `VIS26_DEBT` **2/30** (11: 6, 17: 24).
- ADR: 0047 рев. 32 (шапка, история, D8, инварианты), 0034 рев. 25 (шапка, история, текущий блок D3.1),
  0048 — подраздел «VIS-26, пакет 08», 0049 — дополнение. Allowlist 506 без изм.
- Каскад (§7 спеки): master/VIS30/VIS18/VIS09b/c/f/VIS11/VIS16/17/19/20/21/22/23/24/25/27/28/08a/29/VIS26-01…16 —
  только факты (счётчики, ревизии, списки разрешённых путей/узлов); инварианты и детекторы не ослаблены.
  `test_VIS18::test_vis158` проверяет «грязный» дифф рабочего дерева — после коммита пакета проходит.

## 2. Проверки

- `tests/test_VIS26_08.py -q` — **5 passed** (с детекторами и Chrome).
- Все `tests/test_VIS26*.py -q -m "not slow and not aggregator"` — **70 passed** (включая мастер).
- `tests/test_AI_core_untouched.py -q -k "vis26 or vis30 or vis25 or vis09"` (TEMP=`C:\v2608t`) — **6 passed**.
- `tests/test_VIS30.py`, `tests/test_VIS18.py` — см. отчёт тестера.
- Сборка `SITE_BUILD_DIR=site_out/vis26-08-build python site/build_site.py` — rc 0; `env: lessons 24, slides 512`.
- Chrome 1280×900: 32 слайда, `over = ∅`; `FILL_DEBT_08 = {7,9,11,15,16,17,21,23,24,31}` (min 0.420, слайд 9);
  `SHRUNK_OK_08 = {}` (авто-ужатия нет); minNonScript 20; bodyClientWidth 1824; dots 32; «N / 32»;
  `blockText == section`. Скриншоты слайдов 1, 9, 20 в light+dark и чтения — `site_out/vis26-08-shots/`.
- Известные пре-существующие красные не трогались: `test_VIS09f::test_inv_vis134…`, `test_VIS09e` self-guard
  `var:VIS26_12_BASE`, docker-тесты из `.venv-tests`, браузерные узлы VIS22/VIS25, `test_VIS28::test_vis199_l02_cell36_dom`.

## 3. Файлы

Ноутбук 08, `figures/l08/manifest.json`, `specs/VIS-26-08.md`, `tests/test_VIS26_08.py`, `tests/test_VIS26.py`,
`tests/test_AI_core_untouched.py`, `tests/test_VIS30.py`, `tests/test_VIS18.py`, `tests/test_VIS26_01/16/03/04/05/06/07/09/10/12/13/14/15.py`,
`tests/test_VIS09b/c/f.py`, `tests/test_VIS11/16/17/19/20/21/22/23/24/25/27/28.py`, `tests/README.md`,
`docs/decisions/0047/0034/0048/0049`, отчёты и цикл пакета 08.
