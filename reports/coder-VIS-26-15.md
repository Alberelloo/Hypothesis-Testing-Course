# Кодер · VIS-26, пакет 15 — лекция 15 «Interleaving тестирование»

**База:** `main`, HEAD `138dfa84`. **Спека:** [specs/VIS-26-15.md](../specs/VIS-26-15.md).
**Роль:** кодер (архитектор/кодер/тестер/ревьюер этой сессии — один агент, без под-агентов).

## 1. Что сделано

### 1.1 Ноутбук 15 (ядро ADR_CORE — только метки и новые md)

`1. Дизайн и анализ экспериментов/15. Interleaving тестирование/lecture.ipynb` — только аддитивные изменения
(JSON-модель, `indent=1`, `ensure_ascii=False`, `\n` — round-trip байтный; sha256 `d7bd3b099fd4606d90db9e4cba01a01944bd9485bf2480d7876244eba6e1b804`):

- существующие **56** ячеек байт-в-байт (source/outputs/execution_count/id/прочие metadata), кроме аддитивного
  `metadata.slideshow = {"slide_type": "slide"}` у **8** ячеек: `gen000`, `gen003`, `gen005`, `gen009`, `gen017`,
  `gen023`, `gen033`, `gen052`; source не менялся; `gen027` (VIS-21, source-only, sha `1b68cbfd…25c9`) не тронут;
- вставлено **17 новых markdown-ячеек** `vis26-15-*` (только slides-only: `metadata.slideshow = {"slide_type": ...,
  "only": true}`, без top-level `id`, без ATX): 11 `slide` (`vis26-15-noise`, `-unbiased`, `-unit`, `-gain`,
  `-broken-coin`, `-limits`, `-list-effects`, `-blindspot`, `-methods`, `-counterfactual`, `-checklist`) + 6 `fragment`
  (`-why`, `-model`, `-mixing`, `-decision`, `-power`, `-checks`) — дословно по §4.2 спеки;
- якоря: каждая сразу после своего `after` (§4.1); `l15-sources` остаётся последней, `vis26-15-checklist` — предпоследней.

Итог: 56 → **73** ячейки; меток 0 → **25** (19 slide + 6 fragment); slides-only **17**; deck 11 auto/draft →
**19** marked/draft=false (**2 title + 17 text + 0 columns + 0 hero**); 8 уникальных `section`; фрагментов 6;
`figures == 0` на всех слайдах; `layout_error` нет. Чтение 15 не меняется: **11** слайдов, TOC **12** пунктов
(H1 1 + H2 10 + H3 1; блоков H2/H3 **11** = 9 требуемых + 2 служ.: «Библиотеки» i=1, «Источники» i=72), digest
чтения `7d7c67b15efe2727574a006316c28b27ac6e5742388a8e9b91d8cf4c3ce0de20` (56 видимых ячеек) совпадает с базой.
Групп ENV-06 — 3: `[8,9]`, `[16,17]`, `[39,40]`.

### 1.2 Покрытие TOC (9/9)

| # | Блок | Слайд | Чем покрыт |
|---:|---|---:|---|
| 1 | Почему A/B-тест дорог для сравнения ранжировщиков | 1 | `gen003` (`section`/`title`) + fragment `vis26-15-why` |
| 2 | Модель кликов | 2 | `gen005` + fragment `vis26-15-model` |
| 3 | Как смешивать выдачи | 4 | `gen009` + fragment `vis26-15-mixing` |
| 4 | От кликов к решению | 6 | `gen017` + fragment `vis26-15-decision` |
| 5 | Насколько interleaving чувствительнее A/B-теста | 8 | `gen023` + fragment `vis26-15-power` |
| 6 | Как проверить, что interleaving работает | 10 | `gen033` + fragment `vis26-15-checks` |
| 7 | Ограничения | 12 | `title` нового md `vis26-15-limits` (`gen039`, ATX в строке 4, не в колоде) |
| 8 | Развитие метода и кейсы | 15 | `title` нового md `vis26-15-methods` (`gen049`, 3055 tc → как slide давал `indicator: true`, не в колоде) |
| 9 | Заключение | 17 | `gen052` (`section`/`title`) + новый md-слайд `vis26-15-checklist` (18) |

Служебные `gen001`, `l15-sources`, `gen039`, `gen049` и все code/фигурные/interact-ячейки (включая `gen027`) в колоду
не входят; алиасы не нужны.

### 1.3 Слой, манифест, каскад

- `PINNED_EDITS_VIS26`: `VIS26_KEYS` + `'15'` (14); `cells == {}`; `marks` **158 → 166** (+8); `new` **209 → 226**
  (+17 md; всего 223 md + 3 code); `INSERTED_CELL_IDS` +17; пересечение с `ADR_CORE` — `{'03','07','12','15'}`.
- Перевыгонка l15 (Docker, системный Python 3.13, `TEMP=C:\v2615t`): меняются только `notebook_sha256`
  (`d7bd3b09…b804`), `cache_key` (`baeed209…7e5c`), тайминги двух `interact`; `figures` (13 записей = 13 static-пар),
  имена/sha, 23 SVG-кадра + 2 ref, `numbers.md`, отчёт/baseline/preview — байт-в-байт `138dfa84`.
- Корпус: чтение **512**; колода **504**; ячеек **2042**; меток **492**; slides-only **271**; layouts
  **130/342/13/19**; героев **19**. `VIS26_DONE` 14 лекций; `VIS26_DEBT` **3/58**.
- ADR: 0047 рев. 31, 0034 рев. 24, 0048 — подраздел «VIS-26, пакет 15», 0049 — дополнение. Allowlist 506 без изм.
- Каскад (§7 спеки): тесты пакетов 01/16/03/04/05/06/07/09/10/12/13/14 и master/VIS30/VIS18/VIS09b/c/f/VIS11/VIS16/17/19/20/21/22/23/24/25/27/28/08a — только факты (счётчики, ревизии, списки разрешённых путей/узлов); инварианты и детекторы не ослаблены.
- `test_VIS18::test_vis158` проверяет «грязный» дифф рабочего дерева — после коммита пакета проходит (как в пакетах ранее).

## 2. Проверки

- `tests/test_VIS26_15.py -q` — **5 passed**.
- Все `tests/test_VIS26*.py -q -m "not slow and not aggregator"` — зелёные (после точечного ре-бейзлайна; см. отчёт тестера).
- `tests/test_AI_core_untouched.py -q -k "vis26 or vis30 or vis25 or vis09"` (TEMP=`C:\v2615t`) — **6 passed**.
- Сборка `SITE_BUILD_DIR=site_out/vis26-15-build python site/build_site.py` — rc 0; `env: lessons 24, slides 512`.
- Chrome 1280×900: 19 слайдов, `over = ∅`, `FILL_DEBT_15 = {3,5,7,9,13,14,18}`, min 0.405 (слайд 3),
  `SHRUNK_OK_15 = {1:'20px',2:'20px',4:'20px',6:'20px',8:'24px',10:'24px',17:'28px'}`, minNonScript 20,
  bodyClientWidth 1824, dots 19, «N / 19», blockText == section.
- Известные пре-существующие красные не трогались: `test_VIS09f::test_inv_vis134…` (site/build_site.py после
  README-PR), `test_VIS09e` self-guard `var:VIS26_12_BASE`, docker-тесты из `.venv-tests` (VIS06/VIS07 verify/VIS08a::vis95),
  `test_VIS22::test_vis181_browser_figures_and_screenshots` и `test_VIS25::test_vis191_freshness_and_browser`
  (нет ignored скриншотов), `test_VIS28::test_vis199_l02_cell36_dom` и детектор.

## 3. Файлы

Ноутбук 15, `figures/l15/manifest.json`, `specs/VIS-26-15.md`, `tests/test_VIS26_15.py`, `tests/test_VIS26.py`,
`tests/test_AI_core_untouched.py`, `tests/test_VIS30.py`, `tests/test_VIS26_01/16/03/04/05/06/07/09/10/12/13/14.py`,
`tests/test_VIS09b/c/f.py`, `tests/test_VIS11/16/17/18/19/20/21/22/23/24/25/27/28/08a.py`, `tests/README.md`,
`docs/decisions/0047/0034/0048/0049`, отчёты и цикл пакета 15.
