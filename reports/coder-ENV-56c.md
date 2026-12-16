# Отчёт кодера — ENV-56c: инварианты и линкчек репозитория читки

**Задача:** ENV-56c (спека `specs/ENV-56.md`, §A/B/C, ENV-170…174) · **Коммит:** ENV-56c на `b5e0f9d` (хеш — в ответе кодера: черновой 4865bcf перезаписан amend)
· **Решения:** [ADR 0046](../docs/decisions/0046-reader-repository.md)

## 1. Что сделано

| Пункт | Где | Что |
|---|---|---|
| ENV-171 (уточнён) | `tests/test_ENV56c.py::test_env171_*` | На всех страницах сайта (`docs/**/*.md` + markdown-ячейки `*.ipynb`) нет `**Курс:**`, `**Статус:**`, `**Мини-блок:**`; `**Время:**` — только в строке шапки разминки `> **Семинар:** …` на страницах `course-1/bank/*.md` (это не паспорт). Легенды карты и ссылки на «Лекторий» на странице курса нет. |
| ENV-172 | `test_env172_*` | 27 README экспорта (корень, `lectures/README.md`, `practices/README.md`, 24 README занятий) без внутренних упоминаний — те же `INTERNAL_RX`, что в 56a (для README занятий коды M1–M7 не считаются — метки сценариев, как в 56a). |
| ENV-173 | `tests/linkcheck.py`, `test_env173_*` | Линкчек как модуль + CLI (`python tests/linkcheck.py export <dir>` / `site <docs>`): (а) экспорт — все относительные ссылки `*.md` и markdown-ячеек ноутбуков разрешаются в файл/каталог внутри корня; (б) сайт `--source repo` — ссылки страниц в файл/каталог `docs` или страницу (`page_url`), банк со страницы курса и с главной — `course-1/bank/index.md`, нет репозитория источника и `lectures/bank/`. Детекторы: битая ссылка в копии экспорта → ровно она; дописанные `../../outside.md`, `../env/index.html`, `nope.md` в копии сайта → ровно три проблемы («вне docs», «нет файла», «нет файла»). |
| ENV-174 | `test_env174_*` | Карта в экспорте (`lectures/README.md`): 7 тем = `THEMES`, 24 строки, ссылки = папки читки (практики `../practices/18…24. …/`), уровни BASE/ADVANCED, часы = `hours_canon.HOURS`, порядок строк и строка «Рекомендуемый порядок» = `plan_order()` PLAN.md, Mermaid: 24 узла/24 click, click href = путь из таблицы, порядок click = порядку строк. |
| ADR 0046 | `docs/decisions/0046-reader-repository.md` | Структура репозитория читки, сквозная нумерация, README, карта, паспорт убирается экспортом, ENV-60, «Лекторий» на Pages не публикуется, последствия, что не трогаем. |

Числа в текстах страницы курса (часы) — из `hours_canon.HOURS` через тест, не набраны руками.

## 2. Линкчек (отдельные прогоны, код в `tests/linkcheck.py`)

| Режим | Объект | files | links | broken |
|---|---|---|---|---|
| export (только `*.md`, как в спеке (а)) | Docker-экспорт HEAD 4865bcf (1636 файлов, verify OK) | 41 | 161 | **0** |
| export `--notebooks` (+ markdown-ячейки ноутбуков) | тот же | 1110 | 177 | **0** |
| site (`--source repo`) | `site_build/docs` из этого экспорта | 1175 | 314 | **0** |

До правки (экспорт `b5e0f9d`): export 41 files / 153 links / **broken 17** — все в README практик П2–П7
(раздел «Материалы»: `data/checkout_ab.csv`, `sales.csv`, `stores.csv`, `hotdeals_ab.csv`, `users.csv`,
`plan.csv`, `second_run.csv`, `events.csv`, `pre_period.csv`, `generate_data.py`, `truth.csv`). Причина: сборки
кита несут единую схему ENV-37 (`assignments.csv, orders.csv, plan.json, sessions.csv`), а README исходника
описывают старые файлы и генератор/истину, которые экспорт намеренно исключает. README лекций, банка и три
сгенерированных README были чистыми. По решению формана (расширение границ) пофиксено в экспорте — п. 3.2.

CLI: `python tests/linkcheck.py export <dir>` → `linkcheck export <dir>: files N, links M, broken K`, rc 1 при K > 0.

## 3. Решения по замечаниям 56b и находкам

1. **(2) ENV-171, банк.** Правило уточнено: паспорт — строка `> **Курс:** …`; `**Время:**` в шапке разминки
   банка (`> **Семинар:** … · **Время:** 10–12 минут`, 8 страниц) — не паспорт. Тест: `**Время:**` допустимо
   только в такой строке и только в `course-1/bank/`.
2. **17 битых ссылок в README практик — чинится в экспорте** (`practice-kit/kit/export.py`, `_practice_materials`,
   границы расширены форманом): в снимке README практик строка «- Данные:» раздела «Материалы» заменяется одной
   строкой со ссылками на фактические таблицы `data/` сборки и пояснением, что генератор, ключ истины и манифест
   остаются в исходном репозитории; остальной текст — байт в байт (ENV-164 в `test_ENV34e.py` и снимок в
   `test_ENV56b.py` обновлены: ожидание = `_practice_materials(_strip_passport(источник), имена data/)`, ровно
   одна строка паспорта удалена). README лекций, банка и сгенерированные README не изменились (проверено
   ENV-164: снимок = источник). Исходные README П1–П7 не трогут (`1. …/**` — вне границ); их раздел
   «Материалы» по-прежнему описывает файлы каталога курса — контентная правка на усмотрение формана.
3. **(3) Легенда Mermaid на странице курса.** `ReaderSource.rewrite_course_page` (метод класса, ENV-01 не
   затронут — заморожены только top-level функции): Mermaid → абзац «Карта прохождения — в таблицах ниже по
   семи темам: уровень, опоры и время каждого занятия.», легенда «Сплошная рамка узла — …» удаляется
   (`MAP_LEGEND_RX`). Печать: `course page: mermaid blocks replaced: 1, map legends removed: 1` (ассерты в
   `test_ENV56b.py` и `test_ENV34e_b.py` обновлены — по согласованию с форманом, ровно этот ассерт и два
   комментария; инвариант ENV-163 не тронут).
4. **(4) «Лекторий» на Pages.** Решение (согласовано с форманом): ссылку на «Лекторий» со страницы курса
   **убираем**, `pages.yml` не меняем. Обоснование: бандл `site_build/env/` — 1737 файлов, 170.75 МБ, вне
   `docs/`; требует ядро (`env/serve.py`, `server.json`, CSP `ws://127.0.0.1:*`), на статических Pages не
   исполняет код; публикация `env/` — изменение состава артефакта (ENV-53-WF2 фиксирует команду сборки) и
   решение уровня ENV-59/ADR 0044. Ссылка `../env/index.html` из 56b была битой везде (вне docs). «Лекторий»
   остаётся доступен только локально как главная бандла (`python env/serve.py`) в source- и repo-режиме; в README
   на GitHub — Mermaid-граф без замены. Зафиксировано в ADR 0046.
5. **(5) `practices/README.md` не публикуется страницей** (нет `practices/index.md` в docs) — не чинил; для
   ENV-59 (перевыпуск экспорта и сайта после волны): решить, нужна ли страница «Практики» в nav или раздел
   `practices/README.md` — источник для `course-1/index.md`.
6. **(7)** В ADR 0046 и тексте строки «Данные» — «остаются в исходном репозитории», формулировка «на лекциях» не используется.

## 4. Прогоны

- `python site/build_site.py` (source, рабочее дерево с чужими правками л16): rc 0, `lessons: 24`,
  `playbook pages: 5`, `bank pages: 9`, `env: lessons 24, slides 494`.
- Docker `course-tests`: `python -m practice_kit export` → `OK — предметов 33, файлов 1636, практик 7, коммит 4865bcf`;
  `verify` → `OK — предметов 33, файлов 1636 (лекций 17, практик 7, разминок 9)`.
- `python site/build_site.py --source repo --reader <экспорт>` (`SITE_BUILD_DIR` во временный каталог): rc 0,
  `verify: OK`, `course page: mermaid blocks replaced: 1, map legends removed: 1`, `lessons: 24`, `playbook pages: 5`,
  `bank pages: 9`, `env: lessons 24, slides 492`.
- Docker pytest `tests/test_ENV56.py tests/test_ENV56b.py tests/test_ENV56c.py tests/test_ENV34e.py
  tests/test_ENV34e_b.py tests/test_ENV01.py -q -m "not slow"` (HEAD 4865bcf, 695 с): **156 passed, 3 failed,
  1 deselected**. Разбор трёх красных:
  1. `test_ENV56c.py::test_env173_linkcheck_detects_broken_link_in_site_copy` — мой детектор: ожидал для
     `../env/index.html` класс «вне docs», а линкчек правильно относит её к «нет файла» (от `course-1/` это корень
     сайта, файла там нет). Ожидание исправлено, добавлен третий случай `../../outside.md` → «вне docs».
     Повторный прогон `tests/test_ENV56c.py` в Docker на исправленном коммите: **13 passed** (122 с).
  2. `test_ENV34e_b.py::test_env163_bundle_matches_source_for_same_materials` — расходятся `data/l16.json` и
     `notebooks/l16/lecture.ipynb` source-сборки (рабочее дерево) и repo-сборки (экспорт клона HEAD): в рабочем
     дереве лежат **чужие незакоммиченные правки л16** (`1. …/16. …/lecture.ipynb`, `figures/l16/**`, ENV-58b),
     экспорт же клонирует HEAD. К 56c отношения не имеет, в чистом дереве не воспроизводится: в чистом клоне HEAD (`git clone` без чужих правок) этот тест **passed** (181 с).
  3. `test_ENV01.py::test_ENV01E_diff_within_whitelist` — ожидаемо на момент прогона: в diff base..HEAD были
     файлы вне белого списка — три новых пути 56c и чужой `reports/coder-ENV-56a-layer.md` (задача 56a-layer).
     Форман добавил строки отдельным коммитом ENV-01 (`6980dae`, тот же tip ветки); на нём
     `python -m pytest tests/test_ENV01.py -q -m "not slow"` (хост): **25 passed**.
- Не прогонял: slow-набор (`-m slow`); `tests/test_ENV34e_c.py` не входит в набор задания и от правок 56c не
  зависит (нет ассертов на снимок README практик, «Лекторий», Mermaid).

## 5. Границы и белый список ENV-01

Менялись только: `tests/linkcheck.py`, `tests/test_ENV56c.py`, `tests/test_ENV56b.py`, `tests/test_ENV34e.py`,
`tests/test_ENV34e_b.py` (ассерт замены Mermaid + 2 комментария — по согласованию), `site/build_site.py`
(метод `ReaderSource.rewrite_course_page`, `main`), `practice-kit/kit/export.py` (`_practice_materials` + вызов
в снимке README практик — границы расширены форманом), `docs/decisions/0046-reader-repository.md`,
`reports/coder-ENV-56c.md`. `tests/test_ENV01.py` не тронут. `env/build.py`, `.github/workflows/pages.yml` не менялись.

Строки для `ALLOWED_RX` в `tests/test_ENV01.py` — добавлены форманом коммитом ENV-01 `6980dae`
(до этого `test_ENV01E_diff_within_whitelist` была красной на трёх новых путях 56c и на чужом
`reports/coder-ENV-56a-layer.md`):

```
^tests/linkcheck\.py$
^tests/test_ENV56c\.py$
^reports/coder-ENV-56c\.md$
```

`^docs/decisions/0046-.*\.md$` (797), `^site/build_site\.py$` (445), `^practice-kit/` (660), `^tests/test_ENV34e\.py$` /
`_b\.py$` (699–700), `^tests/test_ENV56b\.py$` (791) — в белом списке уже есть, новых строк сверх трёх выше не нужно.

Чужие правки в рабочем дереве не индексировались: `1. …/16. …/lecture.ipynb`, `figures/l16/**`,
`tests/test_ENV58b.py`, `tests/test_AI_core_untouched.py`, `tests/README.md`, `docs/decisions/0042-*.md`,
`reports/coder-ENV-56a-layer.md`, `reports/coder-ENV-58b.md`.

## 6. Открытое для формана

- ENV-01: строки белого списка добавлены (`6980dae`), `tests/test_ENV01.py` — 25 passed; действий не осталось.
- Хеш: коммит 56c переписан amend'ом после прогонов (черновой `4865bcf` → финальный; хеш — в ответе кодера),
  коммиты формана `85e9230` (56a-слой) и `6e3a018` (ENV-01) переложены поверх без изменения содержимого.
- ENV-59: (а) `practices/README.md` не публикуется страницей; (б) публикация «Лектория» на Pages — если
  решится, вернуть ссылку со страницы курса вместе с проверкой линкчеком; (в) перевыпуск экспорта после волны.
- Контент: README П1–П7 исходника (раздел «Материалы») описывают файлы данных каталога курса, а не сборку кита —
  при желании привести в соответствие (тогда `_practice_materials` останется как страж).
