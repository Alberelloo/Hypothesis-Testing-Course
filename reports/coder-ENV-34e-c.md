# ENV-34e-c — публикация экспорта в AITH-2027 (SHA-256) и переключение стенда (отчёт кодера)

Спека: `specs/ENV-34e.md` §D (публикация, ENV-165), §C (стенд `--source repo`), инвариант **ENV-165**;
`specs/ENV-34.md` §E (E1–E6); `docs/decisions/0044-course-repositories.md` (SHA-1 источника ≠ SHA-256 публичного
репозитория, публикация — импорт, один коммит на публикацию).
Границы: `site/publish_reader.py`, `tests/test_ENV34e_c.py`, этот отчёт. `.github/workflows/pages.yml`,
`tests/test_ENV01.py`, `practice-kit/**`, `env/**`, занятия, кит и часы **не менялись**.

## 1. Что сделано

| Файл | Что в нём |
|---|---|
| `site/publish_reader.py` | Публикация каталога экспорта в публичный репозиторий читки: проверки до push, чистый SHA-256 коммит `Publish <source.commit>`, `git push --force` в `main`, клон и `verify` клона после push. Только stdlib + git. |
| `tests/test_ENV34e_c.py` | ENV-165 на локальном bare-репозитории SHA-256 (сеть не используется): корень = только материалы §B, старый снимок исчез, один коммит, `verify` клона зелёный, подмена/лишний/пропавший файл красные, отказ до push, `--no-push`, SHA-1 remote, порог 100 МБ, коды CLI. |
| `reports/coder-ENV-34e-c.md` | Этот отчёт. |

Коммит: `ENV-34e-c: публикация экспорта в репозиторий читки (SHA-256) и тест ENV-165`. Хеш — в ответе кодера /
`git log -1`. **Фактический push в GitHub не выполнялся** (см. §4).

## 2. Как работает паблишер

```
python site/publish_reader.py --export <dir> --remote <url|локальный путь> [--branch main]
                              [--no-push] [--keep-temp]
```

- `--remote` обязателен (URL или локальный путь; относительный путь разрешается от текущего каталога).
  По умолчанию push выполняется; `--no-push` — тест-режим: коммит собирается и проверяется, remote не меняется.
- Коды: **0** — публикация подтверждена клоном (или тест-режим прошёл); **1** — ошибка проверки/публикации;
  **2** — неверное использование (argparse).
- Только stdlib + git (`argparse`, `hashlib`, `importlib.util`, `json`, `shutil`, `subprocess`, `tempfile`);
  новых зависимостей нет; код кита не менялся.

Порядок:

1. **Проверка remote до тяжёлых шагов.** Если remote — локальный путь и это git-репозиторий, его объектный
   формат обязан быть `sha256`; SHA-1 remote отвергается сразу (иначе push всё равно невозможен).
2. **`verify` экспорта** кодом кита (`practice-kit/kit/export.py` через `importlib`, как в `site/build_site.py`):
   схема, sha256 каждого файла, пропавшие/лишние файлы, запрещённые пути и ключи (E5: истина, `*.py`,
   `student/`, `practice-kit/`, `docs/decisions/`, `reports/`, `seed_search`/`variants`/`closed`/`truth*`).
   Красный `verify` → rc 1, **push не выполняется**.
3. **Проверки до push:** сводка по размеру (общий объём, число файлов, крупнейший файл; отказ, если хоть один
   файл > 100 МБ); повторный проход детектора `forbidden_reason` по всем путям; в корне допустимы только
   `README.md`, `export.json`, `lectures/`, `practices/`, `bank/` (`TOP_ENTRIES` кита).
4. **Сборка снимка** во временном каталоге: копия экспорта без `.git`, проверка побайтного совпадения копии
   с экспортом; `git init --object-format=sha256 -b main`; проверка `rev-parse --show-object-format` = `sha256`;
   `git add -A`; `git commit -m "Publish <source.commit>"`; ещё один `verify` уже с `.git` (проверяет
   сообщение коммита) и проверка, что история — ровно 1 коммит.
5. **Push:** `git push --force <remote> HEAD:refs/heads/main`. Публичный репозиторий — снимок, поэтому история
   не переносится: каждый раз чистый корневой коммит, `main` заменяется целиком, старый снимок исчезает.
6. **Проверка публикации после push (ENV-165):** клон remote в temp → `verify` клона зелёный, объектный формат
   `sha256`, последний коммит ровно `Publish <source.commit>`, в истории 1 коммит, дерево клона побайтно равно
   экспорту. Любой шаг красный → rc 1 с сообщением «push выполнен, но публикация НЕ подтверждена» (в этом
   случае публикация считается неуспешной и требует разбора). Временный каталог удаляется (кроме `--keep-temp`).

Печатается: `экспорт: verify OK …`, `размер: …`, `коммит: 'Publish …' …`, `push: OK …`, `клон: verify OK …`;
в `--no-push` — строка `push: не выполнялся (--no-push); команда: git push --force …`.

## 3. Результаты прогонов

Окружение — Docker `course-tests:latest` (Python 3.12.16, пины `tests/requirements-tests.txt`), как закреплено
в `docs/PROGRESS.md`. Ручной полный прогон 2026-12-16 (экспорт из рабочего дерева на `6f643e1`):

- `python -m practice_kit export --out /tmp/env34ec_manual/reader` — rc 0:
  `OK … — предметов 33, файлов 1625, практик 7, коммит 6f643e107a58`.
  Ожидаемые предупреждения экспорта: `figures/p1…p7/manifest.json: notebook_sha256 не совпадает … фигуры
  устарели; фигуры не экспортируются` (см. §6).
- `site/publish_reader.py --export … --remote /tmp/env34ec_manual/aith.git` (локальный bare SHA-256) — rc 0:
  - `экспорт: verify OK … — предметов 33, файлов 1625`;
  - `размер: 137.2 МБ (1625 файлов), самый большой practices/П4/data/sessions.csv — 9.9 МБ; порог на файл
    100.0 МБ не превышен` (137.2 МиБ = 141 МБ в `du -sh`; **файлов > 100 МБ нет**);
  - `коммит: 'Publish 6f643e107a5856f280fb1d778dcb1613200586ff', ветка main, объектный формат sha256,
    история — один коммит`;
  - `push: OK … → main (--force: снимок заменён целиком)`;
  - `клон: verify OK — предметов 33, файлов 1625; последний коммит 'Publish 6f643e107a58…'; объектный формат
    sha256; история — 1 коммит`.
- Клон remote: `python -m practice_kit verify <clone>` — rc 0, `OK … (лекций 17, практик 7, разминок 9),
  коммит Publish совпал`; корень клона — ровно `README.md`, `bank`, `export.json`, `lectures`, `practices`.
- `python site/build_site.py --source repo --reader <clone>` — rc 0: `verify: OK … предметов 33, файлов 1625`,
  `lessons: 24`, `playbook pages: 5`, `bank pages: 9`, `env: lessons 24, slides 492` (ENV-34e-b работает на
  клоне опубликованного репозитория; различие слайдов с source 494 — материалы практик, см. 34e-b §4).
- `python site/build_site.py` (source, локально) — rc 0: `lessons: 24`, `playbook pages: 5`, `bank pages: 9`,
  `env: lessons 24, slides 494`.
- Docker `pytest tests/test_ENV34e.py tests/test_ENV34e_b.py tests/test_ENV34e_c.py tests/test_ENV01.py -q -m "not slow"`
  — **63 passed, 1 deselected** (343.06 s). Отдельно `pytest tests/test_ENV34e_c.py -q -m "not slow"` —
  **8 passed** (88.96 s). Прогон выполнен до коммита: после коммита `test_ENV01E_diff_within_whitelist`
  потребует строк белого списка из §7 (файл не менялся — `tests/test_ENV01.py` вне границ).

Что проверяет тест ENV-165 (`tests/test_ENV34e_c.py`):

| Проверка | Ожидание |
|---|---|
| Публикация реального экспорта в локальный bare SHA-256 со старым снимком ветки (`PLAN.md`, каталог курса, `practice-kit/`, `tests/`, `reports/`, `docs/decisions/`) | rc 0; старый снимок исчез; в корне только `README.md`, `export.json`, `lectures/`, `practices/`, `bank/`; `*.py`/truth/внутренностей нет; дерево клона = экспорт побайтно; `verify` клона rc 0; `git log` = ровно один коммит `Publish <source.commit>`; формат `sha256` |
| Подмена байта `lectures/01/lecture.ipynb` в клоне | `verify` rc 1, `sha256 не совпал`, CLI rc 1 |
| Лишний `practices/П2/data/truth.json` в клоне | `verify` rc 1, `истина` и `лишний файл` |
| Лишний `practices/П2/notes.txt`, пропавший `bank/index.md` в клоне | `verify` rc 1, `лишний файл` / `отсутствует` |
| Подменённый экспорт и экспорт с `truth.json` до push | паблишер rc 1, причина в stderr, remote пуст (push не было) |
| `--no-push` | rc 0, строка «не выполнялся», remote пуст |
| Локальный SHA-1 remote | rc 1, сообщение про `sha256`, remote пуст |
| Порог размера | `scan_sizes` отвергает файл > limit; на реальном экспорте крупнейший файл ≤ 100 МБ |
| CLI без аргументов / без `--remote` | rc 2 |

Сеть тест не использует: все remote — временные локальные bare-репозитории; `git ls-remote`/`push`/`clone`
идут по локальным путям.

## 4. Фактический push в GitHub — НЕ выполнялся

Решение сознательное: публикация — **необратимая замена `main` целиком** (`--force`) в публичном
`Alberelloo/Design_and_Analysis_of_Experiments-AITH-2027`, и по постановке фактический push делается после
согласования с форманом. Код и тест-режим проверены на локальном SHA-256 remote; push в GitHub — за форманом.

Состояние remote на момент отчёта (только чтение, `git ls-remote aith`):

```
7df6855d0407e088ee30abb2022901064765594a904ffd461cccc9471d5d1c1d  HEAD
7df6855d0407e088ee30abb2022901064765594a904ffd461cccc9471d5d1c1d  refs/heads/main
```

(старый снимок ветки, SHA-256; `export.json` в нём нет — как и описано в спеке §D).

Команды публикации (выполнять после одобрения):

```bash
# 1) экспорт из чистого дерева источника (tracked-файлы должны быть без изменений)
python -m practice_kit export --out /tmp/aith-reader

# 2) тест-режим без push (необязательно, но безопасно)
python site/publish_reader.py --export /tmp/aith-reader \
  --remote https://github.com/Alberelloo/Design_and_Analysis_of_Experiments-AITH-2027.git --no-push

# 3) публикация: проверки -> коммит Publish <source.commit> -> force-push main -> клон -> verify клона
python site/publish_reader.py --export /tmp/aith-reader \
  --remote https://github.com/Alberelloo/Design_and_Analysis_of_Experiments-AITH-2027.git
```

Требуется: доступ на запись в AITH-2027 (HTTPS-креденшл/PAT с правом push или SSH-URL), разрешение
force-push в `main` (если ветка защищена — снять защиту или разрешить force-push владельцу) и
подтверждение, что старый снимок `7df6855…` можно заменить целиком. Паблишер сам проверит клон и вернёт
rc 1, если клон не прошёл `verify`.

## 5. Переключение CI/Pages — предложение, не применено

`.github/workflows/pages.yml` **не менялся**: (1) до фактической публикации AITH-2027 в нём нет `export.json`,
и сборка с `--source repo` упала бы на `verify` — переключать CI раньше публикации нельзя; (2) путь
`.github/workflows/pages.yml` не в белом списке `tests/test_ENV01.py` (файл вне границ задачи); (3) есть
решения владельца (ниже).

Предлагаемая правка `pages.yml` (после публикации; остальные шаги прежние):

```yaml
    steps:
      - uses: actions/checkout@v4                 # код стенда: site/, env/, practice-kit/kit/export.py
      - name: Клон репозитория читки (AITH-2027)
        run: git clone --depth 1 --branch main https://github.com/Alberelloo/Design_and_Analysis_of_Experiments-AITH-2027.git reader
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
          cache: pip
          cache-dependency-path: site/requirements.txt
      - run: pip install -r site/requirements.txt
      - run: python site/build_site.py --source repo --reader reader   # было: python site/build_site.py
      - run: mkdocs build -f site_build/mkdocs.yml -d ../site_out
      # configure-pages / upload-artifact / deploy — без изменений
```

Что нужно решить владельцу:

1. **Где живёт workflow.** Он остаётся в приватном источнике: для `verify` и сборки нужен код стенда
   (`site/`, `env/`, `practice-kit/kit/export.py`), а в публичном репозитории по ENV-165 разрешены только
   материалы (§B). Вариант «перенести workflow в AITH-2027» потребовал бы положить туда код — противоречит
   инварианту. Значит, CI читает приватный источник ради кода и публичный AITH-2027 ради материалов;
   сборка материалов из исходников не идёт (ENV-163 проверен тестом).
2. **Доступ.** AITH-2027 публичный — `git clone` без секретов. Подтвердить, что workflow приватного
   источника может клонировать его без токена (или выдать `GITHUB_TOKEN`/PAT с правом чтения).
3. **Триггер.** Сейчас `on: push: branches: [main]` источника; публикация в AITH-2027 не создаёт push в
   источнике. Варианты: (а) `workflow_dispatch` вручную после каждой публикации (минимум правок);
   (б) `schedule:` (например, раз в сутки) — сам подтянет новый снимок; (в) `repository_dispatch` из
   паблишера/внешнего шага (потребует токен и сети в паблишере — вне текущего stdlib+git). Рекомендация:
   (а) + при желании (б).
4. **Ветка/имя репозитория.** `main` и URL AITH-2027 зафиксированы в шаге клона; при смене домена —
   параметр/переменная репозитория.
5. **`--source source`** остаётся локальным/отладочным; значение по умолчанию в `build_site.py` не меняется
   (спека §C).
6. **Публикация и CI** — один владелец действия: сначала §4, затем правка `pages.yml` + строка белого
   списка для неё (§7).

## 6. Устаревшие фигуры практик (решение — за архитектором/владельцем, не чинилось)

Факт (34e-a §5.1, повторён в прогоне): `figures/p1…p7/manifest.json` относятся к старым ноутбукам курса;
`notebook_sha256` не совпадает со сборками кита; `export` их пропускает с предупреждением (иначе экспорт
невозможен). Следствие: в читке у практик нет предрасчитанных кадров `interact`/фигур, «Лекторий» показывает
сохранённый вывод; у лекций фигуры на месте.

Варианты:

- **A. Пересобрать фигуры под сборки кита (рекомендуется, если интерактив практик нужен курсу).** Расширить
  `figures/build.py` снимать кадры/фигуры для `practice.ipynb` сборки кита и обновить `figures/p1…p7/manifest.json`
  (`notebook_sha256` = хеш экспортируемого ноутбука). После этого `export` включит фигуры в
  `practices/<ПN>/figures/**`, стенд получит интерактив практик. Это отдельная задача (правки `figures/build.py`
  и `figures/p*`, вне 34e-c); объём — 7 практик, нужны прогоны в `course-tests`.
- **B. Осознанно отказаться от фигур практик.** Убрать/приглушить предупреждение `export`, закрепить в
  спеке/ADR, что практики читаются по сохранённому выводу, а фигуры — только у лекций. Дёшево, честно, но
  теряется предрасчитанная интерактивность 7 практик (её и так нет в текущем экспорте).
- **C. Оставить старые фигуры как есть / подмешивать в читку.** Не рекомендуется: манифест не соответствует
  ноутбуку, нарушается правило «фигуры совпадают с экспортируемым ноутбуком» и `verify`/ENV-162-логика;
  старые фигуры вводят читателя в заблуждение.

В 34e-c ничего не менялось: это отдельное решение и отдельная задача.

## 7. Что осталось (владельцу/форману)

- **Публикация AITH-2027** — одобрить и выполнить команды §4 (фактический push не делался).
- **Белый список `tests/test_ENV01.py`** (файл не менялся; после коммита `test_ENV01E_diff_within_whitelist`
  увидит новые файлы). Добавить рядом с блоком ENV-34e-a (строки 687–692):

  ```python
      # ENV-34e-c (публикация экспорта в SHA-256 AITH-2027, ENV-165)
      r"^site/publish_reader\.py$",
      r"^tests/test_ENV34e_c\.py$",
      r"^reports/coder-ENV-34e-c\.md$",
  ```

  При включении правки `pages.yml` дополнительно нужна строка `r"^\.github/workflows/pages\.yml$"`.
- **CI/Pages** — применить предложенную правку §5 после публикации и решить вопросы триггера/доступа.
- **Фигуры практик** — выбрать вариант A или B (§6).
- **Ссылки.** Снимки README/ноутбуков в читке по-прежнему содержат ссылки на приватный источник; стенд
  переписывает их в страницы стенда и URL AITH-2027 (34e-b), но читатель на GitHub видит ссылки на приватный
  репозиторий. Выбор «снимок без изменений + переписывание стендом» (сейчас) vs переписывание ссылок в
  экспорте (ломает побайтный снимок ENV-164) — за архитектором; в этой задаче не менялось.
- **`practice-kit/README.md`** — команды `export`/`verify`/публикации там не описаны (вне границ 34e-c);
  обновить отдельно.
- **Реальные записи ревью** (34d) вместо заглушек — как и было в 34e-a.

## 8. ENV-34e-c-fix: EOL-байты снимка и клона (коммит `ENV-34e-c-fix: пост-пушная проверка клона без CRLF`)

Задача: после публикации в `Alberelloo/Design_and_Analysis_of_Experiments-AITH-2027` (main,
`7d0bb7b7…`, сообщение `Publish a5da6cac2496d94a513519f9b7dde211ea4b5842`) пост-пушная проверка клона
на Windows падала с `sha256 не совпал с манифестом`. Границы: `site/publish_reader.py`,
`tests/test_ENV34e_c.py`, этот отчёт; повторный push не выполнялся.

### 8.1 Причина (фактически подтверждена)

На хосте Git for Windows: `C:/Program Files/Git/etc/gitconfig` → `core.autocrlf=true`. Паблишер
выполняет git-вызовы без подавления EOL-преобразований, и в снимке нет `.gitattributes` (export его
не содержит и добавлять его нельзя). Отсюда два независимых искажения байтов:

1. `git add -A` в чистом временном снимке при `core.autocrlf=true` нормализует CRLF→LF в blob'ах.
   Экспорт содержит файлы с разными окончаниями (исходники курса хранятся побайтно из-за
   `* -text` в `.gitattributes` источника): например, `lectures/01/lecture.ipynb` в экспорте — CRLF,
   `bank/*.md` — LF. В опубликованном снимке часть CRLF-файлов стала LF-blob'ами, а `sha256`
   в `export.json` записан по исходным байтам экспорта.
2. `git clone` без `-c core.autocrlf=false` на Windows превращает все текстовые файлы рабочей копии
   в CRLF, в том числе LF-файлы (`bank/*.md`), — отсюда падение с `bank/*.md`.

Фактическая проверка опубликованного main (клон в temp, `python -m practice_kit verify <clone>`):

- клон с `-c core.autocrlf=false` (байты = blob'ы GitHub): **rc 1, 21 ошибка** — 4 файла
  `lectures/{01,02,04,05}/lecture.ipynb` и 17 файлов `lectures/*/figures/manifest.json`
  (`sha256 не совпал с манифестом — файл изменён`); остальные файлы, включая `bank/*.md`, сходятся;
- клон по умолчанию на Windows (autocrlf=true): **rc 1, 1222 ошибки** (CRLF во всех текстовых
  файлах клона, включая `bank/*.md`).

**Вывод: текущий опубликованный коммит `7d0bb7b7…` не побайтно совпадает со своим `export.json`**
(21 файл был нормализован в LF при `git add`) ни при каком одном режиме EOL — ни LF-клон, ни
Windows-клон не проходят `verify`. Ожидаемого `OK … (лекций 17, практик 7, разминок 9)` на текущем
GitHub-клоне получить нельзя; для исправления нужна повторная публикация исправленным паблишером
(не выполнялась по постановке). Новый тест ниже на реальном экспорте из HEAD (`a5da6ca`) с
исправленным паблишером даёт зелёный `verify` клона, т.е. повторная публикация того же источника
исправленным кодом даст корректный снимок.

### 8.2 Что изменено

- `site/publish_reader.py`: добавлен `GIT_NO_EOL = ['-c', 'core.autocrlf=false', '-c', 'core.safecrlf=false']`
  и включён во **все** git-вызовы паблишера (`_git`): init/add/commit/push/клон. Байты экспорта
  сохраняются в blob'ах снимка и в рабочей копии клона независимо от system/global git config;
  `.gitattributes` в репозиторий не добавляется, набор файлов снимка не меняется. Docstring
  паблишера дополнен пунктом про EOL.
- `tests/test_ENV34e_c.py`:
  - `_git` теста дополнен `-c core.autocrlf=false` (тестовые клоны побайтны на любом хосте);
  - `_run`/`_publish` принимают `env`; `_autocrlf_env` пишет global config с `core.autocrlf=true`
    и `core.eol=crlf` (эмуляция Git for Windows в Docker);
  - новый тест `test_env165_clone_verify_with_autocrlf_config`: локальный bare SHA-256 remote,
    публикация реального экспорта под autocrlf=true-конфигом → rc 0, `клон: verify OK`, байты клона
    совпадают с экспортом (включая CRLF там, где он в экспорте), CLI `verify` — `OK`;
    детектор — перевод `bank/index.md` клона в CRLF → `verify` rc 1, `sha256 не совпал`.
- `tests/test_ENV01.py` не менялся: строки белого списка для `site/publish_reader.py`,
  `tests/test_ENV34e_c.py`, `reports/coder-ENV-34e-c.md` уже есть (строки 691–693).

### 8.3 Прогоны

- Docker `course-tests:latest`, `python -m pytest tests/test_ENV34e_c.py tests/test_ENV34e.py tests/test_ENV34e_b.py -q -m "not slow"`
  — **39 passed, 1 deselected** (309.67 s).
- Отдельно новый тест: `pytest tests/test_ENV34e_c.py -q -m "not slow" -k autocrlf` — **1 passed**
  (77.60 s).
- `python site/build_site.py` — rc 0: `lessons: 24`, `playbook pages: 5`, `bank pages: 9`,
  `env: lessons 24, slides 494`.
- GitHub-клон (`-c core.autocrlf=false`, remote main `7d0bb7b7…`): `verify` rc 1, 21 ошибка (см. §8.1);
  повторный push не выполнялся.

Коммит: `ENV-34e-c-fix: пост-пушная проверка клона без CRLF`; хеш — в ответе кодера / `git log -1`
(отчёт входит в сам коммит, поэтому хеш в нём не записан).
