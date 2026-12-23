# Кодер · VIS-26, пакет 17 — лекция 17 «A/B-тесты в компаниях»

**База:** `main`, HEAD `4349ab1d`. **Спека:** [specs/VIS-26-17.md](../specs/VIS-26-17.md).
**Роль:** кодер (архитектор/кодер/тестер/ревьюер этой сессии — один агент, без под-агентов).

## 1. Что сделано

### 1.1 Ноутбук 17 (не ADR_CORE, не CORE_KEY — только метки и новые md)

`1. Дизайн и анализ экспериментов/17. AB тесты в компаниях/lecture.ipynb` — только аддитивные изменения
(JSON-модель, `indent=1`, `ensure_ascii=False`, LF; sha256
`ef9125bb300951c2642ade431726916c8bad8d4ce6ff8ecf8496623514459490`):

- существующие **76** ячеек байт-в-байт (source/outputs/execution_count/id/прочие metadata), кроме аддитивного
  `metadata.slideshow = {"slide_type": "slide"}` у **11** ячеек: `cell-000` (H1-титул), `cell-003`, `cell-005`,
  `cell-008`, `cell-020`, `cell-025`, `cell-031`, `cell-055`, `cell-062`, `b17-process`, `b17b-intro` (H2-ячейки
  с ATX в первой строке);
- вставлено **32 новых markdown-ячейки** `vis26-17-*` (только slides-only: `metadata.slideshow = {"slide_type": ...,
  "only": true}`, без top-level `id`, без ATX): 28 `slide` + 4 `fragment` — дословно по §4.2 спеки;
- якоря: каждая сразу после своего `after` (§4.1); `l17-sources` остаётся последней, `b17c-infra` предпоследней.
  `playbook/*.md` не тронуты (отдельные страницы mkdocs, не входят в TOC чтения).

Итог: 76 → **108** ячеек (77 md + 31 code); меток 0 → **43** (39 slide + 4 fragment); slides-only **32**;
deck 23 auto/draft → **39** marked/draft=false (**7 title + 32 text + 0 columns + 0 hero**); 11 уникальных
`section`; фрагментов 4; `figures == 0` на всех слайдах; `layout_error` нет. Чтение 17 не меняется: **23**
слайда, TOC **28** пунктов (H1 1 + H2 15 + H3 12; блоков H2/H3 **27** = 24 требуемых + 3 служ.: «Библиотеки»
i=1, «Конец первой пары» i=71, «Источники» i=107), digest чтения
`bb8a46fb149398eca3df2465d6b7a1f848b1dfdd28d61a338e59cac75dc4f068` (76 видимых ячеек) совпадает с базой.
Групп ENV-06 — 7 (как в базе).

### 1.2 Покрытие TOC (24/24)

| # | Блок | Слайд | Чем покрыт |
|---:|---|---:|---|
| 1 | Зачем компании нужна платформа | 1 | `cell-003` (solo title, tc 1308) |
| 2 | Устройство платформы | 2–3 | `cell-005` + fragment `vis26-17-platform` |
| 3 | Деление пользователей на группы | 4–6 | `cell-008` (solo title, tc 1134) |
| 4 | Качество хеша | 7–8 | `cell-020` + fragment `vis26-17-hash-quality` |
| 5 | Параллельность тестов | 9–11 | `cell-025` (solo title, tc 1186) |
| 6 | Пересечения тестов | 12–20 | `cell-031` (solo title, tc 778) |
| 7 | Аддитивность | 15 | title `vis26-17-additivity` |
| 8 | Проверять все пары? | 17 | title `vis26-17-pairs` (алиас; `_bold_lead` срезает «?») |
| 9 | Что значит взаимодействие для решения | 19 | title `vis26-17-decision` |
| 10 | Изолировать или пересекать | 20 | title `vis26-17-isolate` |
| 11 | Надёжность платформы | 21–22 | `cell-055` (solo title, tc 1143) |
| 12 | Культура и процесс | 23 | title `vis26-17-culture` (`cell-059` 2089 tc, ATX не в первой строке — вне колоды) |
| 13 | Кейсы компаний | 24 | title `vis26-17-cases` (`cell-060` 2199 tc вне колоды) |
| 14 | Заключение | 25–26 | title `vis26-17-conclusion` (`cell-061` 2184 tc вне колоды) |
| 15 | Эксперимент-ревью: найдите шесть ошибок | 27–31 | `cell-062` + fragment `vis26-17-review` |
| 16 | Дизайн-документ: новая выдача в каталоге | 28 | title `vis26-17-review-doc` |
| 17 | Итог ревью | 31 | title `vis26-17-review-summary` |
| 18 | Процесс эксперимента: от гипотезы до решения | 32–35 | `b17-process` (solo title, tc 1112) |
| 19 | Роли | 33 | title `vis26-17-roles` |
| 20 | Если тестов 5–10 в квартал | 34 | title `vis26-17-small` |
| 21 | Задание после занятия | 35 | title `vis26-17-task` |
| 22 | Когда тест пошёл не так: SRM и «серый» результат | 36–38 | `b17b-intro` + fragment `vis26-17-after` |
| 23 | Если сработал SRM | 37 | title `vis26-17-srm-runbook` |
| 24 | Если результат «серый» | 38 | title `vis26-17-gray` |

Служебные `cell-001`, `b15-session-break`, `l17-sources`, длинные H2 `cell-059/060/061`, H3-ячейки и все 31
code-ячейка (включая 19 фигурных) в колоду не входят; алиасы: один, `VIS26_ALIASES['17']` → слайд 17. В колоде
нет фигур и code-ячеек; 19 старых фигур остаются в чтении.

### 1.3 Слой, манифест, каскад

- `PINNED_EDITS_VIS26`: `VIS26_KEYS` + `'17'` (16 ключей: 02 — VIS-25); `cells == {}`; `marks` 191 (+11);
  `new` 303 (+32 md; всего 300 md + 3 code); `INSERTED_CELL_IDS` +32; пересечение с `ADR_CORE` —
  `{'03','07','12','15'}`.
- Перевыгонка l17 (Docker, системный Python 3.13, `TEMP=C:\v2617t`): изменены только `notebook_sha256`
  `8ae7976a…` → `ef9125bb…` и `cache_key` `f83ef062…` → `9727e606…`; figures (19 записей), имена/sha, 38
  static-файлов, `numbers.md`, отчёт/baseline/preview — байт-в-байт `4349ab1d`. `--verify` — OK.
- Корпус: чтение **512**; колода **515**; ячеек **2119**; меток **594**; slides-only **348**;
  layouts **112/382/2/19**; героев **19**. `VIS26_DONE` 17 лекций; `VIS26_DEBT == {}` (долг пуст).
- ADR: 0047 рев. 34, 0034 рев. 27, 0048 — подраздел «VIS-26, пакет 17», 0049 — дополнение. Allowlist 506 без изм.
- Каскад: master (`VIS26_DONE/DEBT`, `VIS26_ALIASES['17']`, пустой долг, DEBT-детектор под пустой долг),
  `test_AI_core_untouched.py` (слой +11/+32), `test_VIS30.py` (корпус/слой), `test_VIS09b/c/f.py` (17 marked,
  stream_l17 == [], VIS-130: 84/28/36/27), `test_VIS136.py` (свидетель переполнения — синтетический слайд 12
  из слайда чтения l17[7] `cell-031`; DOM-id `cell-39`), `test_VIS11/16/17/18/19/20/21/22/23/24/25/27/28/08a`,
  `test_ENV06/31/33/40/57c/67`, `_facts.py`, `tests/README.md` — только факты; детекторы не ослаблены.
- Попутно исправлены две коллизии широких замен: `0.2126` в тестовых WCAG-функциях VIS17/21 и sha
  `5a5fbdf451697c…` в test_VIS24 восстановлены (это были не факты, а арифметика/хеш).

## 2. Проверки

- `tests/test_VIS26_17.py -q` — **6 passed** (VIS-193.17; VIS-194.17 тексты; VIS-194.17 Chrome; VIS-195.17;
  VIS-196.17 границы; VIS-195.17 digest чтения).
- Все `tests/test_VIS26*.py -q -m "not slow and not aggregator"` — см. отчёт тестера.
- `tests/test_AI_core_untouched.py -q -k "vis26 or vis30 or vis25 or vis09"` (TEMP=`C:\v2617t`) — см. тестер.
- Сборка `SITE_BUILD_DIR=site_out/vis26-17-build python site/build_site.py` — rc 0; `env: lessons 24, slides 512`.
- Chrome 1280×900: 39 слайдов, `over = []`; `FILL_DEBT_17` — 29 слайдов (min 0.245, слайд 31);
  `SHRUNK_OK_17 = {1:'28px',21:'28px',32:'24px'}`; `SHRUNK_TITLE_17 = {1:'44px',21:'44px',32:'40px'}`;
  minNonScript 20; bodyClientWidth 1824; dots 39; «N / 39»; `blockText == section`. Скриншоты слайдов 1, 10, 24
  light/dark и чтения — `site_out/vis26-17-shots/`.

## 3. Файлы

Ноутбук 17, `figures/l17/manifest.json`, `specs/VIS-26-17.md`, `tests/test_VIS26_17.py`, `tests/test_VIS26.py`,
`tests/test_AI_core_untouched.py`, `tests/test_VIS30.py`, `tests/test_VIS26_01/03/04/05/06/07/08/09/10/11/12/13/14/15/16.py`,
`tests/test_VIS09b/c/f.py`, `tests/test_VIS11/16/17/18/19/20/21/22/23/24/25/27/28/08a.py`, `tests/test_VIS136.py`,
`tests/README.md`, `docs/decisions/0047/0034/0048/0049`, отчёты и цикл пакета 17.
