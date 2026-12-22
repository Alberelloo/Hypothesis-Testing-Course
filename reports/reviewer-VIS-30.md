# Ревьюер · VIS-30 — текст чтения = оригинальные ноутбуки; тезисы слайдов = slides-only слой

**Вердикт: PASS.** Инварианты VIS-205, VIS-206, VIS-207, VIS-208 — **PASS**. Реализация соответствует спеке
`specs/VIS-30.md` (с уточнением `b189c01`), колоды сохранены 1:1, границы соблюдены, ослаблений нет.

- Ветка `autonomous-merged`, HEAD на момент ревью `d37ce14`; база спеки/белого списка `2c9d773`; реализация
  `ae65ba3`/`2398840`; круг 2 — `d5fe06a`; отчёт тестера круга 2 — `d37ce14`.
- Загружены навыки `course-pipeline`, `lecture-authoring`, `visual-design`, `stats-review`.
- Режим — лёгкий (Docker/перевыгонка/широкие прогоны не запускались). Ревьюер ничего не правил, кроме этого отчёта.
- Чужие `docs/design/course-presentation.{md,docx,pdf}` — modified в рабочем дереве, в коммит-дифф не входят, не трогались.

## 1. Как проверялось (независимо от тестов)

1. Прочитаны спека, отчёты кодера (`reports/coder-VIS-30.md` вкл. §6) и тестера (`reports/tester-VIS-30.md` вкл. §9).
2. Просмотрены диффы: `2c9d773..HEAD` (49 путей), `env/build.py`, `env/js/deck.js`, `e29f645..d5fe06a`
   (круг 2: `test_AI_core_untouched.py`, `test_VIS27.py`), `tests/viz-figures-config.json`, `tests/test_VIS30.py`.
3. Собственными скриптами (scratch в ignored `site_out/vis30-review/verify.py`, `facts.json`; не коммитятся):
   - своя сборка сайта `SITE_BUILD_DIR=site_out/vis30-review-build` → rc 0, `env: lessons 24, slides 512`;
   - чтение 7 лекций сверено И с `git show <база>:<путь>` **чистой моделью чтения** (независимо от `env/build.py`),
     И с `build_lesson_data` от базовых ноутбуков (digest, видимые, структура слайдов чтения, TOC);
   - колоды: собраны данные из ноутбуков `dd16765` с манифестами `dd16765` и сравнены канонические deck-digest
     с текущими и с константами теста (пересчёт с нуля, не доверие константе);
   - корпус/группы/only/метки — по собранным данным 24 занятий; алиасы 02 — якоря буквально в md-source слайдов;
   - границы: `git diff --name-only 2c9d773 HEAD` против `allowlist_registry.flatten()` (491 rx); счётчики
     `assert`/`def test_` по каждому изменённому тест-файлу против `dd16765`; манифесты/отчёт/превью/фикстуры;
   - синтетика механизма: прямая проверка `_slides_only`/`build_lesson_data` (8 невалидных случаев + subslide/fragment).
4. Точечные прогоны pytest (нативно, `.venv-tests`, `PYTHONUTF8=1`, `TEMP=TMP=TMPDIR=site_out/v30t`, `-p no:cacheprovider`,
   каждая сессия отдельная; логи `site_out/vis30-logs/reviewer-*.log`).
5. Проверка портов: процессов `http.server 8010` нет, порт 8010 не слушается; процессы 8765 не трогались.

**Итог независимой проверки: `PROBLEMS 0`** (все критерии §9 спеки сошлись).

## 2. Критерии приёмки A1–A6 → доказательство → статус

| Критерий | Доказательство (независимый замер ревьюера) | Статус |
|---|---|---|
| **A1.** Чтение 7 лекций = база; 02 восстановлен | `verify.py`: чистая модель чтения текущих ноутбуков побайтно равна `git show <база>` для всех 7; digest чтения = §2.2 для всех 7; видимые **127/91/85/71/85/82/86**; слайдов чтения **30/30/18/25/29/27/32**; структура слайдов чтения (состав/порядок `(type, source)`) = сборке базового ноутбука; тезисы 02 в чтении — 0 (23 клона и 22 only не в чтении) | **PASS** |
| **A2.** Колоды 1:1 | Пересчёт с нуля: deck-digest текущих данных == deck-digest сборки `dd16765` == константа теста для всех 7: 02 `9d3511c4adaf…`, 01 `be60215da76f…`, 16 `eccb600233e8…`, 03 `4c5c69a6dd28…`, 04 `87886175635a…`, 05 `a2c22c10b127…`, 06 `028f0ee9830e…`; `split=marked`, `draft=false`; 28/26/18/40/23/26/27 (509); layouts 02 1/19/0/8, 01 1/22/0/3, 16 2/14/0/2, 03 15/20/0/5, 04 1/22/0/0, 05 4/21/0/1, 06 2/25/0/0; корпус 161/297/32/19, героев 19 | **PASS** |
| **A3.** Механизм slides-only | `_slides_only`: строго `true`, только `slide/subslide/fragment` у markdown/code, `auto` → BuildError; синтетика pass; в данных only: `role=skip`, `slides_only=True`, `slide=None`, source+outputs; обычные notes/skip без source/outputs; у content/fragment ключа нет; only нет в `data.slides`/TOC/группах/solution; все 168 only в колоде; 45/28/2/25/22/21/25; остальные 17 — 0 | **PASS** |
| **A4.** TOC 02 и покрытие | TOC 02 = база: 23 всего / 18 требуемых (список совпал с §5.2 дословно); 18/18 алиасов, оба якоря каждого буквально в md-source слайда; `_vis26_problems(datas, manifest) == []`; `VIS26_DONE` = 7 лекций (02→VIS-25); `VIS26_DEBT` = 10/146 | **PASS** |
| **A5.** Каскад ре-бейзлайнов | layers 0/16/22, 0/95/123, 24/24/23, `INSERTED_CELL_IDS`=197; манифесты 7: diff-ключи ⊆ {notebook_sha256, cache_key, interact}, `figures` byte-equal, sha ноутбука в манифесте = sha файла; diff `figures/` от `dd16765` = ровно 7 `manifest.json`; report/preview/baseline не изменены (sha `cbbe2ed3de0a…`, `d19993bcdfb7…`, fp `8b878a4b34bb…`); ADR 0047 rev 23, 0034 rev 17, 0049 новый, 0048 упоминает VIS-30; README тестов обновлён | **PASS** |
| **A6.** Границы | `git diff --name-only 2c9d773 HEAD`: 49 путей, **все** покрыты `allowlist_registry.flatten()` (491); FOREIGN docs не в диффе; замороженные пути (`course_viz`, `design`, `site`, `figures/runner.py`, `figures/build.py`, `docs/PROGRESS.md`, `IMPROVEMENT-BACKLOG.md`, `specs/VIS-19/20/22/25/26`) — дифф пуст; изменены только 7 целевых ноутбуков; `read.js`/`render.js`/`app.css` — без диффа от `dd16765`; `env` дифф = ровно `build.py`+`deck.js` | **PASS** |

## 3. Инварианты VIS-205…VIS-208

### VIS-205 — PASS
- 02: **172** ячейки (143 md + 29 code), 64 метки, 45 only; 24 оригинала = `65f83cd` (sha = `PINNED_EDITS_VIS30['cells']`,
  `slideshow` снят), 23 клона `vis30-02-t-*` стоят ровно после своих оригиналов, их source = тезис `dd16765`, метка =
  роль прототипа + `only:true`, `metadata.id` = id; клона у `--d4eWgNUL7o` нет, сам он восстановлен; 22 VIS-25 new — only,
  source не изменён. Без only и клонов 02 побайтно равен `dd16765`, кроме ровно 24 оригиналов (изменены только `source` и
  `metadata.slideshow`; прочие поля/metadata без slideshow равны).
- 01/16/03/04/05/06: снятие `only` из текущего ноутбука даёт **побайтно** `dd16765`; only-метки = ровно VIS-26 new
  (28/2/25/22/21/25); число ячеек не изменилось.
- 02 TOC: 23/18, список требуемых совпал с §5.2. Остальные: 21/17, 11/9, 24/15, 22/17, 19/15, 29/25; есть 5 служебных.
  Видимые ячейки 16 — **85** (а не 87 из брифа/отчёта кодера; 87 — всего ячеек = 85 видимых + 2 only).
- Выборочная сверка 02 с `65f83cd` (source равен буквально): `j6qO7TW6mdP_` («Сегодня мы поговорим о фундаменте…»),
  `PsZii5EdGQID` («1. **Superiority Tests…»), `pCN3YAobmTzY` («## Идеальное тестирование»), `uXne4pn7mQgA-2`
  («### Ключевая идея РКИ…»), `c102`, `c110`, `--d4eWgNUL7o` («#### Параметрические тесты»).
- Корпус: чтение 512 (все 24), cells 1939, колода 509, метки 318, only 168.

### VIS-206 — PASS
- Deck-digest: текущие данные == сборка `dd16765` == константа `test_VIS30.DECK_DIGEST` для всех 7 (см. таблицу выше).
  Покрытие 02: 18/18 через 18 алиасов (якоря проверены буквально), 01 17/17, 16 9/9, 03 15/15, 04 17/17, 05 15/15, 06 25/25.
- only: 168/168 входят в `deck.slides[*].cells`, ни одна не `solution`; 02 — исходные 24 в колоду не входят,
  клоны входят с ролью прототипа, 6 code-схем с прежними id/outputs.
- `VIS26_DONE` 7 лекций; `VIS26_DEBT` 10/146; `_vis26_problems` пуст.

### VIS-207 — PASS
- Дифф `env/build.py` от `2c9d773` — ровно §3.2: `_slides_only`, вызов в `_cell_meta`, auto-guard в `_analyze`,
  ветка only в `_strip_slideshow`, `slides_only` в `_deck_marked_slides`, `slides_only`/source-outputs в
  `build_lesson_data`. `env/js/deck.js` — одна строка 318; `read.js`/`render.js`/`app.css` байт-равны `dd16765`.
- Прямая синтетика ревьюера: 8 невалидных случаев (`only` строка/1/false/без slide_type/notes/skip/auto/raw) —
  все дают BuildError с нужным сообщением; валидные subslide/fragment only — `role=skip`, `slides_only=True`, `slide=None`,
  не в `data.slides`, в колоде.
- Данные: только 7 лекций имеют `only` в metadata (168); в данных — `role=skip`, `slides_only`, `source`, `outputs`,
  `slide=None`; обычные notes/skip — без source/outputs по всем 24; группы чтения 54/120; 02 — ровно
  `[{'id':'g1','kind':'code','cells':[131,132,133]}]`; only-code в группах — 0; TOC чтения не содержит only.
- Тесты не вакуумны: `tests/test_VIS30.py` — 7 `def test_`, **108 assert** (тестер +18), все 7 прошли; детекторы
  (подмена source, показ only в чтении, пропажа only, пропажа слайда) присутствуют и красные на мутантах.

### VIS-208 — PASS
- Диффы `2c9d773..HEAD`: 49 путей, вне allowlist — 0; FOREIGN docs не входят; в diff только §10.1-файлы + ратификация
  `tests/viz-figures-config.json` (`b189c01`, +5 строк: одно узкое `paragraph_exceptions` для `l02/vis25-02-fig-criterion`
  с reason; путь уже покрыт блоком VIS-05). Файлы `figures/` от `dd16765` — только 7 манифестов; отчёт/превью/базлайн
  и фикстуры не изменены, `sha`/fingerprint совпали.
- Слои: `PINNED_EDITS_VIS25` 0/16/22, `VIS26` 0/95/123, `VIS30` 24/24/23, `INSERTED_CELL_IDS` 197; `_facts.adr_revision`
  47→23, 34→17; ADR 0049 на месте.
- Неослабление: по 24 изменённым тест-файлам число `assert` и `def test_` не уменьшилось нигде (по `dd16765`); в
  `test_VIS30.py` 108 assert / 7 тестов; нормализации имён фигур нет (`figures` списки манифестов 1:1 `dd16765`).
- **Оценка фиксов круга 2 (`d5fe06a`)** — все законны:
  1. `test_vis08a_pinned_layer_guards`: мутант `restore_deleted` теперь вставляет удалённую `#41` на её **базовую**
     позицию (`kept[41]` после изъятия `INSERTED_CELL_IDS`), а не по устаревшему raw-индексу 61. Защита
     `_pinned_vis08a_layer_errors` и требования к сообщению детектора не менялись («удалена записью VIS-08a, но на дереве
     присутствует» / «мертва» по-прежнему обязательны). Guard не ослаблен.
  2. `test_neg_env43_pinned_detectors`: из выбора «markdown/code-ячейки вне записи» исключены только id клонов VIS-30
     (`v30_new`); общий хвост сообщения `(cid): source изменён вне чисел` для остальных сохранён. Логика слоя VIS-30 на
     клонах покрыта VIS-30-детекторами. Не ослабление.
  3. `test_vis198_projection_only_outputs_ten_cells`: локальная карта старых позиций (82/93/102/111/121 → записи TARGETS
     99/110/119/128/140) — в этом тесте из `cur` изымаются 23 клона, поэтому позиции = базе `7cf69d9`; в остальных тестах
     VIS-27 ключи новые. Из `changed` исключены только VIS-25-new (единственное отличие — `only:true`) и VIS-30-оригиналы;
     для них внутри цикла сохранены явные assert'ы (source == база, only is True, metadata без only == база, прочие ключи
     == база; для оригиналов — sha VIS-30 и `slideshow is None`). Итог «изменено ровно 10+extra» прежний. Не ослабление.
  4. `test_neg_env42b_pinned_detectors`: для предсуществующего пересечения VIS-26-метки `05/78` (`c82d5e19276f`) с
     ENV-42b ожидания приведены к фактическим хвостам ветки VIS-26 (по одному на мутацию; по-прежнему требуется ровно
     одна ошибка). Ветка `_notebook_errors` не менялась; падало и на `dd16765` — это долг старого слоя, не VIS-30.
- **Тестер-усиление** `test_VIS30.py`: 90 → 108 assert, 0 удалено, 7 тестов; добавлены прямая сверка чтения с
  git-базами, only на raw → BuildError, only в auto для subslide, only-индексы не в groups по корпусу, обычные skip/notes
  без source/outputs, метки 318, реестр 491/13 rx, sha отчёта/превью/fingerprint, `preview_problems == []`, ратификация
  viz-figures-config. Ок.

## 4. Точечные прогоны (логи; все сессии отдельные)

| Команда | Результат |
|---|---|
| `SITE_BUILD_DIR=site_out/vis30-review-build python site/build_site.py` | rc 0; `lessons: 24`; `env: lessons 24, slides 512` |
| `site_out/vis30-review/verify.py` | `PROBLEMS 0`; corpus cells 1939 / read 512 / deck 509 / layouts 161-297-32-19 / groups 54/120 / marks 318 / only 168 |
| `pytest tests/test_VIS30.py -q` | `.......` → `7 passed in 11.73s` |
| `pytest tests/test_VIS27.py -q` | `........` → `8 passed in 9.23s` |
| `pytest tests/test_AI_core_untouched.py -q -k "vis08a_pinned_layer_guards or env43_pinned or env42b_pinned or vis30"` | `.....` → `5 passed, 82 deselected in 48.98s` |
| `pytest tests/test_VIS25.py -q -m "not slow and not aggregator"` | `......` → `6 passed in 20.37s` |
| Порт 8010: `Get-NetTCPConnection -LocalPort 8010` / `Win32_Process` | слушателей 0; процессов `http.server 8010` нет; 8765 не трогались |

## 5. Замечания (не блокируют PASS)

1. **Среда, не VIS-30:** полный `test_AI_core_untouched.py` (в отчёте тестера) — 2 падения (`test_inv_4_generator_run_p4`
   — генератор П4 не воспроизводит CSV в окружении; `test_neg_8_p3_stub_and_socket_block_network` — `python -I`/cp1251
   и офлайн kagglehub); `test_VIS08a::test_inv_vis95_build_verify` — docker npipe в `.venv-tests`, под системным Python
   проходит. Ревьюер полный файл не перепрогонял (лёгкий режим); целевой срез 5/5 зелёный.
2. **FOREIGN:** `docs/design/course-presentation.{md,docx,pdf}` — чужая правка в рабочем дереве; в коммит-дифф VIS-30 не
   входят, не трогались. В boundary-тестах VIS-16/17/19/22 эти 3 пути добавлены в `ALLOWED_RX` (с комментарием «чужая
   правка параллельного трека») — приемлемая средовая адаптация к грязному дереву; после коммита чужого трека запись
   стоит снять/пересмотреть, чтобы границы не были шире нужного.
3. **Отчёт кодера (текст, не код):** в таблице §1 «видимых чтения» для 16/03/04/05/06 указаны 87/96/107/103/111 — это
   общее число ячеек, а не видимые ячейки чтения; фактические видимые — **85/71/85/82/86** (как у тестера). Столбец
   «TOC чтение/колода» озаглавлен неточно. Данные, тесты и отчёт тестера корректны; на приёмку не влияет.
4. **Предсуществующий долг:** пересечение VIS-26-метки `05/78` с записью ENV-42b в `_notebook_errors` (сообщение ветки
   VIS-26 перехватывает ENV-42b) не исправлено по существу, а только пере-бейзлайнены ожидания теста; это не регрессия
   VIS-30 (падало и на `dd16765`), но вопрос порядка веток стоит завести отдельной задачей.
5. **Ратификация** `paragraph_exceptions` для `vis25-02-fig-criterion` (l02): узкая (один cell), причина осмысленная
   (после code-схемы теперь восстановленный оригинал `--d4eWgNUL7o`, тезисы — в клонах колоды); правило
   `missing_paragraph` для остальных действует; отчёт/превью байт-равны `dd16765`. Ослаблением не считаю.

## 6. Вердикт

**PASS** — VIS-205, VIS-206, VIS-207, VIS-208. Задачу VIS-30 можно закрывать (обновление `docs/PROGRESS.md` и статуса
в `IMPROVEMENT-BACKLOG.md` — форман после PASS; в рамках ревью они не правились). Блокировка VIS-26 (пакет 07+) снята.
