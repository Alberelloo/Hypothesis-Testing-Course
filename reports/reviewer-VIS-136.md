# VIS-136 — отчёт ревьюера (VIS-137/138)

**Задача:** VIS-136 · Слайды: не показывать индикатор `.deck-overflow` до `document.fonts.status === 'loaded'` (холодный deep-link). **Спека:** `specs/VIS-136.md` (`0d84954`). **Проверял:** коммиты `8e3fd2a` (кодер) и `c4c0b21` (тестер) поверх `0d84954`, ветка `autonomous-merged`. **Базы байт-равенства:** `c8ed12f` (функции `deck.js`, заморозка `test_VIS09d.py`), `7edd436` (VIS-09b/09e/09f и `test_ENV01`), `8ebcf37` (вторая база `test_ENV01`). **Дерево:** чистое, кроме untracked `research/` (не трогал).

## Вердикт: PASS

- **VIS-137 — PASS.** Правка `env/js/deck.js` — ровно одна строка `:353` (+1/−1); `autoShrink`/`contentOverflow`/`fit` и три функции VIS-135 байт-равны `c8ed12f`; до `document.fonts.status === 'loaded'` пометка `.deck-overflow` не создаётся даже при реальном переполнении; после `fonts.ready`/`loadingdone` пересчёт по факту. Подтверждено моим независимым CDP-замером (свежий профиль на каждый сценарий, cache off, `Fetch`-холд woff2, метрики 1280×900 до навигации, без resize), структурным стражем с мутантами и целевыми прогонами.
- **VIS-138 — PASS.** Дифф `0d84954..c4c0b21` ⊆ разрешённых путей; замороженные ноутбуки/`figures/**`/`design/**`/`env/**` (кроме `deck.js`)/CSS/ADR/бэклог/PROGRESS не затронуты; `test_VIS09d.py` байт-равен `c8ed12f`; `test_VIS09b.py` — только `_open_slide` (+1); `test_VIS09e/09f.py` — только разрешённые Т.3 места; `test_ENV01.py` — ровно 4 шаблона VIS-136 без комментариев (+4 от `c8ed12f`, +8/−0 от `7edd436`, +14/−0 от `8ebcf37`); мутанты красные; VIS-135/136/100–104/124/125/130/132/133/28/29/101 не ослаблены.
- Открытых блокеров нет. Замечания ниже — неблокирующие (мелкая устаревшая фраза в комментарии теста; наблюдение о границах AST-стража).

## Критерии приёмки → доказательства → статус

### VIS-137 (поведение/UX)

| Критерий | Доказательство | Статус |
|---|---|---|
| `deck.js` — единственная правка `:353` (+1/−1) | `git show 8e3fd2a -- env/js/deck.js`: `-  if (contentOverflow()) {` → `+  if (contentOverflow() && (!document.fonts \|\| document.fonts.status === 'loaded')) {`; `git diff --numstat 0d84954..c4c0b21 -- env/js/deck.js` = `1 1`; в файле условие на `:353`, `autoShrink();` `:352`, `awaitSlideFonts();` `:360`, тело `mark` `:354-359` дословно | PASS |
| `autoShrink`/`contentOverflow`/`fit` и три функции VIS-135 байт-равны `c8ed12f` | мой разбор тел функций (результат: `autoShrink EQUAL`, `contentOverflow EQUAL`, `fit EQUAL`, `refreshSlideAfterFonts EQUAL`, `awaitSlideFonts EQUAL`, `watchSlideFonts EQUAL`, `renderSlide DIFF` — только строка условия); тест 1 `test_VIS136.py` зелёный; `EQUAL` для `openSlides`/`showSlide`/`closeSlides` | PASS |
| До `loaded` пометка не создаётся даже при переполнении | мой замер 16-14: `loading 48px 24px False 862 / 832` (`markExists False` — узла `.deck-overflow` в DOM нет); 02-19: `loading 56px 28px False 781 / 826` (`markExists False`); 02-1: `loading 24px 24px False 954 / 832` (`markExists False`) | PASS |
| После `fonts.ready`/`loadingdone` — по факту | 16-14: `loaded 48px 24px False 803 / 832`; 02-19: `loaded 60px 32px False 795 / 821`; 02-1: `loaded 24px 24px True 921 / 832` (`markExists True`) | PASS |
| Холодный 16-14: 48/24 = 2N/N, 0 переполнения, индикатор `false`, URL сохранён, без resize | мой замер: до `862/832`, после `803/832` (≤ `832+1`), `bodyScrollHeight`/`canvasScrollHeight` в `site_out/vis136/reviewer-measure.json` не превышают client; `search='?view=slides&slide=14'`, `hash='#l16'`; тест 2 Chrome зелёный | PASS |
| Холодный 02-19: 60/32, без переполнения/индикатора | мой замер: `56px 28px` → `60px 32px`, `795/821`, `indicator False`; тест 3 Chrome зелёный | PASS |
| Холодный 02-1: до `ready` индикатора нет, после `ready` `true` | мой замер: до `24px 24px False 954/832`, после `24px 24px True 921/832`; тест 4 Chrome зелёный | PASS |
| Тёплый путь 02-1 и `l11[5]` — `true`; закрытое вью — no-op | мой замер: `warm_02_1 ... True 921/832 ?view=slides&slide=1#l02`, `warm_l11_5 ... True 11368/832 ?view=slides&slide=5#l11`; два `loadingdone` в закрытом вью: `{'canvas': False, 'open': False, 'search': '', 'hash': '#l02'}` / `#l11`; тест 5 Chrome зелёный | PASS |
| URL/тема/`scrollY`/`k`/текст не меняются | мой замер: по всем холодным сценариям и сценариям отказа `search/hash/theme/scrollY/k/titleText` до и после совпали (`k 0.666667`, `scrollY 0`, `theme dark`) | PASS |
| Повторные `loadingdone` идемпотентны | тест 5/тест VIS-135 (Chrome, 16 passed) + таблица тестера (два `loadingdone` до и после `loaded` — без изменений кеглей/индикатора/URL); мой замер закрытого вью — no-op | PASS |
| Детекторы: «показ до ready» → красный; «никогда» → красный; база `c8ed12f` страж не проходит | мой независимый прогон `_structure_problems`: текущий `[]`, база `c8ed12f` — непусто (`True`); мутанты `show-before-ready`, `never`, `no-contentOverflow`, `status-loading` — `red: True`; поведенческие тесты 6/7 Chrome: `indicator true 862` при `fonts loading` у мутанта (а), `indicator false` при `921` у мутанта (б) | PASS |
| `location.reload`/`setTimeout` не введены | в `_structure_problems` проверки есть; текущий `deck.js` зелёный; новых вхождений нет (тело `renderSlide` отличается только условием) | PASS |

### VIS-138 (границы/стражи)

| Критерий | Доказательство | Статус |
|---|---|---|
| Дифф `VIS-136:` ⊆ разрешённых путей | `git diff --numstat 0d84954..c4c0b21`: `env/js/deck.js 1/1`, `reports/coder-VIS-136.md 76/0`, `reports/tester-VIS-136.md 262/0`, `tests/README.md 1/0`, `tests/test_ENV01.py 3/0`, `tests/test_VIS09b.py 1/0`, `tests/test_VIS09e.py 31/12`, `tests/test_VIS09f.py 3/3`, `tests/test_VIS135.py 194/52`, `tests/test_VIS136.py 945/0` — все в спеке «Границы» | PASS |
| Обязательные пути в диффе | все 9 обязательных (`env/js/deck.js`, `test_VIS136.py`, `test_VIS135.py`, `test_VIS09b.py`, `test_VIS09e.py`, `test_VIS09f.py`, `test_ENV01.py`, `tests/README.md`, `reports/coder-VIS-136.md`) — в списке выше | PASS |
| Ноутбуки, `figures/**`, `design/**`, `env/**` кроме `deck.js`, CSS, ADR, `specs/VIS-09*`, бэклог/PROGRESS не в диффе | `git diff --name-only 0d84954..c4c0b21` = только 10 файлов из таблицы выше; `git diff c8ed12f..HEAD` дополнительно содержит `specs/VIS-136.md` и `IMPROVEMENT-BACKLOG.md` — только в коммите спеки `0d84954` (учётный, старт окна задачи); `env/css/app.css`, `env/build.py`, `render.js`, `read.js` — 0 строк диффа; `site_out/vis136/` не закоммичен (ignored) | PASS |
| `tests/test_VIS09d.py` байт-равен `c8ed12f` | `git diff c8ed12f..HEAD -- tests/test_VIS09d.py` — 0 строк; тест 8 проверяет байт-равенство (`base_d == read_bytes()`) | PASS |
| `tests/test_VIS09b.py` — только `_open_slide` (+1) | `git diff 7edd436..HEAD -- tests/test_VIS09b.py`: одна вставка `+    env26._wait(cdp, "document.fonts.status === 'loaded'", timeout=20)` в `_open_slide` до ожидания `.deck-cell`; `_FONT_FACTS_JS` и `test_vis28_29...` байт-равны (тест 8, мой `_vis09b_only_open_slide_problems` = `[]`; мутант «снятие ожидания» — `red: True`) | PASS |
| `tests/test_VIS09e.py`/`test_VIS09f.py` — только разрешённые Т.3 места | `git diff` показывает: 09e — `_VIS09B_ALLOWED_FNS` +`'fn:_open_slide'`, `VIS136_ENV01_RX`/`EXTRAS` (4+4), `_env01_guard_problems` (ветки `+8/-0`/`+14/-0`), докстринги и пояснительные комментарии; 09f — `VIS09B_ALLOWED_FNS` +`'fn:_open_slide'` и VIS-134 (`(14, 0)` + комментарий). Мой прогон `_vis09e_rebaseline_problems`/`_vis09f_rebaseline_problems` от `7edd436` — `[]`; мутанты снятия `fn:_open_slide` — `red: True` | PASS |
| `tests/test_ENV01.py` — ровно 4 шаблона VIS-136 без комментариев; счётчики | `git show 0d84954 -- tests/test_ENV01.py` — `+1` (`^specs/VIS-136\.md$` в коммите спеки); `git diff 0d84954..c4c0b21` — `+3` (`tests/test_VIS136\.py`, отчёты ролей, циклы); `git diff --numstat 7edd436..HEAD` = `8 0`, `8ebcf37..HEAD` = `14 0`. Мой `_env01_problems` (test_VIS136) = `[]`, `_env01_problems` (test_VIS135, база 7edd436) = `[]`; мутанты «удалить строку», «дубль», «лишняя строка», «комментарий» — `red: True` | PASS |
| Блоки VIS-09e/09f/135/136 — по одному разу; лишние/удалённые/дубли — красные | тесты 8/9 `test_VIS136.py` и детекторы `test_VIS135.py` зелёные в Docker; мои мутанты — `red: True` | PASS |
| `FROZEN_TEST_FILES` → только 09d — оценка | обоснованно: 09b/09e/09f выведены из байт-равенства потому, что Т.3 прямо разрешает их точечную правку; вместо заморозки они закрыты точными allowlist-стражами (`_only_allowed_changes`, `_allowed_set_problems`, `_vis09b_only_open_slide_problems`, `_vis09e/09f_rebaseline_problems`), которые требуют ровно ожидаемых изменений и ловят любое иное изменение top-level узлов/вне разрешённых диапазонов. Это не ослабление: наоборот, 09b теперь обязан содержать ожидание шрифтов (база без него красная), а 09e/09f должны иметь точные множества/счётчики. Остаточный нюанс: AST-страж `test_VIS136` не видит добавленные модульные комментарии/докстринг, но это закрывает строчный страж `_changed_outside_allowed` в `test_VIS135` (прогон обоих в одном наборе). | PASS |
| Мутанты: удаление строки/дубль/лишняя строка/комментарий/снятие ожидания шрифтов/правка VIS-28/29/снятие `fn:_open_slide` — красные | мой прогон: `env01 delete/duplicate/extra/comment red: True`; `09b wait removed red: True`; `09e/09f allowlist rollback red: True`; тесты 9 `test_VIS136` и 4b/4a `test_VIS135` зелёные в Docker; Chrome тест 6/7 детекторов зелёный | PASS |
| Не ослаблены VIS-130/132/133/100…104/124/125/28/29/101 | их файлы в диффе не менялись (`test_VIS09d.py` 0 строк, 09e/09f — только разрешённые Т.3 места); Docker: 89 passed (включая структурные проверки этих инвариантов); Chrome тестером: 09d/09e/09f browser — 12 passed; мой Chrome-прогон VIS-136/135/09b browser — 16 passed (включая VIS-28/29) | PASS |
| `tests/test_VIS136.py`: нет литерала `slides <число>` (ENV-181); свои helper'ы; без импорта сборщика/helper'ов VIS-тестов | `Select-String 'slides \d'` по `tests/test_VIS136.py` — нет совпадений; импорты только `ast/difflib/json/re/shutil/subprocess/time/pathlib/pytest`; `pytest.importorskip('test_ENV26')` только в браузерной фикстуре; кегли — `design/tokens.json` (`_slide_fonts`/`_min_font`); факты — `site_out/vis136/` (ignored) | PASS |
| `tests/README.md` — запись после `:479`; `env/README.md`, ADR не менялись | `git diff 0d84954..c4c0b21 -- tests/README.md`: добавлена строка «История правок: VIS-136…» (итог `+1` от `c8ed12f`); `env/README.md` и `docs/decisions/` в диффе отсутствуют | PASS |
| Сборка сайта и токены | нативно: `lessons: 24`, `playbook pages: 5`, `bank pages: 9`, `env: lessons 24, slides 513`, `rc=0`; `design/build_tokens.py --check` → `design/tokens.json: OK`, `rc=0` | PASS |
| Регресс-прогоны | Docker: `89 passed, 28 skipped in 254.12s (0:04:14)`; Chrome: `16 passed, 36 deselected in 58.15s` (6 VIS-136 + 4 VIS-135 + 6 VIS-09b) | PASS |

## «Если шрифты не загрузились» — оценка

Проверено моим независимым сценарием (`Fetch.failRequest`, `errorReason: Failed`) и сценарием «зависший запрос» (холд не снят):

- **Отказ загрузки:** `document.fonts.ready` разрешается, `document.fonts.status` становится `loaded`, пометка считается по фактическим fallback-метрикам: 16-14 — `indicator True` при `contentBottom 862 > bodyClientHeight 832` (`48px/24px`), 02-19 — `indicator False` (`56px/28px`, `781/826`). То есть при ошибке шрифтов индикатор в итоге показывается по факту, а не остаётся скрытым.
- **Зависший без ответа запрос:** `status` остаётся `loading`, индикатор скрыт (`markExists False`, `862/832`), пока запрос не завершится.

Оценка: **приемлемо, PASS не блокирует.** Это свойство Font Loading API (`FontFaceSet.ready` разрешается и при ошибке), таймаут прямо не вводится спекой (Т.1, «Риски»), для штатного холодного deep-link поведение корректно; при недоступном сервере шрифтов пользователь видит fallback-текст без индикатора — заявленная цена решения.

## Замечания (неблокирующие)

1. **Устаревший комментарий в `tests/test_VIS135.py:1023`** (в `test_inv_vis136_task_boundaries`): «`test_ENV01`: +4/-0 строк и ровно три новых шаблона (спека уже была в базе)» — фактически `_env01_problems` уже ждёт `+8/-0` и `VIS-135 ∪ VIS-136`. Код и проверки верны, расходится только комментарий. Не блокирует PASS; поправить при следующей правке файла.
2. **Границы AST-стража `test_VIS136.py`:** `_only_allowed_changes` для 09e/09f сравнивает top-level узлы, поэтому модульные комментарии/докстринг вне узлов им не ловятся; но строчный `_changed_outside_allowed` в `test_VIS135.py` ловит изменения вне разрешённых диапазонов, а оба теста идут в одном наборе. Ослаблением не является.
3. **Комментарии в `test_VIS09e.py`** перед `VIS136_ENV01_RX` (3 строки) не перечислены в спеке дословно, но лежат рядом с разрешёнными Т.3 константами, на проверки не влияют (стражи `[]`) и в пределах смысла Т.3. Не блокирует.
4. **`test_ENV01.py`: «+4 строки»** — фактически 1 строка шаблона спеки в `0d84954` + 3 строки у кодера `8e3fd2a`; итог от `c8ed12f` `+4/-0`, от `7edd436` `+8/-0`, от `8ebcf37` `+14/-0` — соответствует примечанию спеки.
5. **Chrome-прогон тестера (b):** `16 passed, 36 deselected` = 6 VIS-136 + 4 VIS-135 + 6 VIS-09b; совпадает с моим независимым прогоном (`16 passed, 36 deselected in 58.15s`).

## Дословные логи

### Docker (целевой набор + регресс)

```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS136.py tests/test_VIS135.py tests/test_VIS09b.py tests/test_VIS09d.py tests/test_VIS09e.py tests/test_VIS09f.py tests/test_ENV01.py -q -m "not slow" -p no:cacheprovider -rfEs
```

```
SKIPPED [6] tests/test_VIS136.py:311: нет headless-браузера (Chrome/Edge/Chromium): браузерная проверка пропущена
SKIPPED [4] tests/test_VIS135.py:335: нет headless-браузера (Chrome/Edge/Chromium): браузерная проверка пропущена
SKIPPED [6] tests/test_VIS09b.py:1725: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [2] tests/test_VIS09d.py:898: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [1] tests/test_VIS09e.py:573: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [4] tests/test_VIS09e.py:431: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [1] tests/test_VIS09e.py:888: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [1] tests/test_VIS09e.py:1150: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [3] tests/test_VIS09f.py:535: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
89 passed, 28 skipped in 254.12s (0:04:14)
```

### Chrome нативно

```
.venv-tests\Scripts\python.exe -m pytest tests/test_VIS136.py tests/test_VIS135.py tests/test_VIS09b.py -k browser -q -p no:cacheprovider -rfE
```

```
................                                                         [100%]
16 passed, 36 deselected in 58.15s
```

### Сборка сайта и токены (нативно)

```
$env:PYTHONUTF8='1'; .venv-tests\Scripts\python.exe site\build_site.py
```

```
lessons: 24
playbook pages: 5
bank pages: 9
env: lessons 24, slides 513
rc=0
```

```
.venv-tests\Scripts\python.exe design\build_tokens.py --check
```

```
design/tokens.json: OK
tokens_rc=0
```

### Мой независимый CDP-замер (свежий профиль на сценарий, cache off, Fetch-холд `*vendor/fonts/*.woff2`, 1280×900 до навигации, без resize)

Скрипт — `%TEMP%\vis136-r-measure.py` (инфраструктура `test_ENV26`, свой `_MEASURE_JS`, helper'ы `test_VIS136` не импортировались); факты — `site_out/vis136/reviewer-measure.json` (ignored).

```
cold_16_14 | before: loading 48px 24px False 862 / 832 ?view=slides&slide=14 #l16
cold_16_14 | after : loaded 48px 24px False 803 / 832 ?view=slides&slide=14 #l16 k 0.666667 scrollY 0 theme dark
cold_02_19 | before: loading 56px 28px False 781 / 826 ?view=slides&slide=19 #l02
cold_02_19 | after : loaded 60px 32px False 795 / 821 ?view=slides&slide=19 #l02 k 0.666667 scrollY 0 theme dark
cold_02_1 | before: loading 24px 24px False 954 / 832 ?view=slides&slide=1 #l02
cold_02_1 | after : loaded 24px 24px True 921 / 832 ?view=slides&slide=1 #l02 k 0.666667 scrollY 0 theme dark
warm_02_1 | loaded 24px 24px True 921 / 832 ?view=slides&slide=1 #l02 closed {'canvas': False, 'open': False, 'search': '', 'hash': '#l02'}
warm_l11_5 | loaded 48px 24px True 11368 / 832 ?view=slides&slide=5 #l11 closed {'canvas': False, 'open': False, 'search': '', 'hash': '#l11'}
fail_16_14 | before: loading 48px 24px False 862 / 832 ?view=slides&slide=14 #l16
fail_16_14 | after : loaded 48px 24px True 862 / 832 ?view=slides&slide=14 #l16 k 0.666667 scrollY 0 theme dark
fail_02_19 | before: loading 56px 28px False 781 / 826 ?view=slides&slide=19 #l02
fail_02_19 | after : loaded 56px 28px False 781 / 826 ?view=slides&slide=19 #l02 k 0.666667 scrollY 0 theme dark
hung_16_14 | before: loading 48px 24px False 862 / 832 ?view=slides&slide=14 #l16
hung_16_14 | after : loading 48px 24px False 862 / 832 ?view=slides&slide=14 #l16 k 0.666667 scrollY 0 theme dark
```

Дополнительно из фактов: `markExists` до `ready` — `False` во всех холодных сценариях; `search/hash/theme/scrollY/k/titleText` до и после пересчёта совпали во всех сценариях (`unchanged: True`).

### Независимая проверка стражей и мутантов (без правки файлов)

```
structure current: []
structure base (must be non-empty): True
mutant show-before-ready red: True
mutant never red: True
mutant no-contentOverflow red: True
mutant status-loading red: True
env01 current v136: []
env01 current v135(7edd436): []
env01 delete VIS-136 line red: True
env01 duplicate VIS-136 line red: True
env01 extra line red: True
env01 comment red: True
09b current: []
09b wait removed red: True
09e rebaseline from 7edd436: []
09f rebaseline from 7edd436: []
09e allowlist rollback red: True
09f allowlist rollback red: True
```

### Байт-равенство функций `env/js/deck.js`

```
autoShrink EQUAL
contentOverflow EQUAL
fit EQUAL
refreshSlideAfterFonts EQUAL
awaitSlideFonts EQUAL
watchSlideFonts EQUAL
renderSlide DIFF
openSlides EQUAL
showSlide EQUAL
closeSlides EQUAL
```

`renderSlide` отличается только строкой условия (`if (contentOverflow()) {` → `if (contentOverflow() && (!document.fonts || document.fonts.status === 'loaded')) {`).

## Итог

**PASS** по VIS-137 и VIS-138. Критерии приёмки 1–5 и инварианты VIS-137/138 выполнены; мутанты и детекторы красные; регресс зелёный; сборка сайта и токены зелёные. Остаточные замечания неблокирующие. Обновление `docs/PROGRESS.md` и статуса в `IMPROVEMENT-BACKLOG.md` — задача формана (в границы ревьюера не входит).
