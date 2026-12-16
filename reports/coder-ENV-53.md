# ENV-53 — CI и Pages собирают сайт из репозитория читки; README кита (отчёт кодера)

Постановка — задача ведущего ENV-53 (спеки-файла нет): переключить `.github/workflows/pages.yml` на сборку из публичного
репозитория читки (specs/ENV-34e.md §D «CI/Pages переводится на клон публичного репозитория», ADR 0044 п. 5; ENV-163 —
стенд читает только код стенда и читку) и описать команды кита в `practice-kit/README.md`. Опора: `reports/coder-ENV-34e-c.md`
§5 (предложение по workflow и вопросы) и §8 (EOL-байты клона). HEAD на момент работы — `aad5e7b` (про модель), ветка
`autonomous-merged`, дерево чистое.

Границы: `.github/workflows/pages.yml`, `practice-kit/README.md`, `tests/test_ENV53.py`, этот отчёт. `tests/test_ENV01.py`,
`1. …/**`, `env/**`, `practice-kit/kit/**`, `practice-kit/skeletons/**`, `practice-kit/cases/**`, `ai-track/**`, часы
**не менялись**.

## 1. Что изменено

| Файл | Что в нём |
|---|---|
| `.github/workflows/pages.yml` | Сборка из репозитория читки: разреженный чекаут кода стенда → `git clone` публичного AITH-2027 → `build_site.py --source repo --reader reader` → прежние шаги MkDocs/Pages. Триггеры: push в `main`/`autonomous-merged` по `paths` + `workflow_dispatch`. Комментарий в шапке: откуда что берётся, когда запускать, что делать после публикации. |
| `practice-kit/README.md` | Новый раздел «Репозиторий читки: `export`, `verify`, публикация (ENV-34e)»: три команды, коды 0/1/2, состав экспорта, что проверяет `verify`, порядок публикации, полный цикл и запуск Pages. В «Команды» добавлены `export`/`verify`/`publish_reader.py`; в «Каталог» — `kit/export.py`, `export.toml`, `reviews/`; убрано устаревшее «Экспорт по манифесту (34e) не входит». |
| `tests/test_ENV53.py` | ENV-53-WF1…WF4 (pages.yml через `yaml.safe_load`, PyYAML уже в `tests/requirements-tests.txt`) и ENV-53-RD1 (README); 17 мутаций workflow + 4 мутации README — красные. |
| `reports/coder-ENV-53.md` | Этот отчёт. |

Коммит: `ENV-53: CI и Pages собирают сайт из репозитория читки; README кита`; хеш — в ответе кодера / `git log -1`
(отчёт входит в коммит, поэтому хеш в нём не записан).

## 2. Workflow: что и почему

Шаги job `build` (до → после):

1. `actions/checkout@v4` с `sparse-checkout: site, env, practice-kit/kit` (cone mode). Приватный источник нужен только ради
   кода стенда: `site/build_site.py`, `site/extra.css`, `site/img_alt.py`, `env/build.py` (+ `env/**`), `practice-kit/kit/export.py`
   (`verify`; импортирует только stdlib — сверенено по импортам). Каталог курса «1. …», `figures/`, `PLAN.md`,
   `practice-kit/{skeletons,cases}` в runner не попадают: ENV-163 исполняется самим CI, а не только тестом.
2. `git -c core.autocrlf=false clone --depth 1 --branch main https://github.com/Alberelloo/Design_and_Analysis_of_Experiments-AITH-2027.git reader`
   (было: nothing — материалы брались из чекаута). Публичный репозиторий — токен не нужен. `core.autocrlf=false`: sha256
   в `export.json` считаются по байтам экспорта, преобразование EOL ломает `verify` (34e-c-fix §8.1); на `ubuntu-latest` это
   значение по умолчанию — флаг документирует требование и защищает на self-hosted runner с `autocrlf=true`. `--depth 1`:
   в `main` один коммит `Publish …`, история не нужна. Затем `git -C reader log -1` — в логе CI видно, какой снимок собран.
3. `pip install -r site/requirements.txt` — без изменений (`cache: pip` по `site/requirements.txt` — файл в sparse-наборе).
4. `python site/build_site.py --source repo --reader reader` (было: `python site/build_site.py`). `verify` клона выполняется
   внутри (`ReaderSource.verify`): расхождение sha256, лишний/пропавший файл → rc 1, сборка отменена.
5. `mkdocs build -f site_build/mkdocs.yml -d ../site_out`, `configure-pages`, `upload-pages-artifact(site_out)`, job `deploy`
   (`deploy-pages`, `needs: build`) — без изменений; `permissions: contents: read, pages: write, id-token: write` сохранены.

**Триггер.** `push` в `main` и `autonomous-merged` с фильтром `paths` (`site/**`, `env/**`, `practice-kit/kit/**`,
`.github/workflows/pages.yml`) **и** `workflow_dispatch`. Обоснование: (а) сайт зависит от кода стенда (источник) и снимка в
AITH-2027; правка только материалов источника на сайт больше не влияет, поэтому push по иным путям — не триггер (иначе каждый
коммит в курс переиздавал бы тот же сайт); (б) публикация в AITH-2027 не создаёт push в источнике, паблишер — stdlib+git без
GitHub API (ENV-34e §D), автоматической связки нет → ручной `workflow_dispatch` после публикации; это описано в шапке workflow
и в README кита. `main` оставлен, чтобы существующее поведение (деплой с `main`) не пропало; рабочая ветка по ADR 0044 —
`autonomous-merged` (на origin есть: `10ed7eb3…`, он же опубликован в AITH-2027).

Секреты: в файле нет `secrets.*` (проверяет тест WF1); `GITHUB_TOKEN` используется только actions/checkout (автоматически,
`contents: read`) и deploy-pages. Клон читки — анонимный.

## 3. Локальная проверка шагов workflow

Модель CI: разреженный worktree с тем же набором путей (`git worktree add --no-checkout`, `sparse-checkout init --cone`,
`set site env practice-kit/kit` — в worktree остались корневые файлы, `env/`, `site/`, `practice-kit/{kit,…}`); свежий клон
AITH-2027; Docker `course-tests:latest` (Python 3.12.16), клон примонтирован `:ro`.

- Клон: `git -c core.autocrlf=false clone --depth 1 https://github.com/Alberelloo/…-AITH-2027.git <tmp>/reader` → rc 0 (10,4 с);
  `ea407876f85bd042d9a36c55736c5ac8404269007c70b0f1f09c535d759c5907 Publish 10ed7eb3b5739e52feaa8d799eb93aea3ac8fbd6`,
  объектный формат `sha256`, корень `README.md export.json lectures/ practices/ bank/`, 1625 файлов. `git ls-remote` без токена
  ответил тем же `main`.
- `python -m practice_kit verify <clone>` (хост) → rc 0: `OK … — предметов 33, файлов 1625 (лекций 17, практик 7, разминок 9),
  коммит Publish совпал`.
- Docker, `/work` = разреженный worktree, `/reader` = клон (`:ro`), `pip install -r site/requirements.txt` в venv контейнера
  (как шаг 3), затем шаги 4–5 workflow:

  ```
  == build_site --source repo
  verify: OK /reader — предметов 33, файлов 1625
  lessons: 24
  playbook pages: 5
  bank pages: 9
  env: lessons 24, slides 492
  build_site rc=0
  == mkdocs build
  mkdocs rc=0
  INFO    -  Converting notebook (execute=False): /work/site_build/docs/course-1/l17.ipynb
  INFO    -  Converting notebook (execute=False): /work/site_build/docs/course-1/p7.ipynb
  INFO    -  Documentation built in 37.39 seconds
  == site_out
  404.html assets course-1 extra.css index.html search sitemap.xml sitemap.xml.gz
  files: 98
  ```

  Ожидаемые `lessons: 24`, `env: lessons 24`, `slides: 492` — совпали (492, а не 494 source-режима: у практик в экспорте нет
  фигур, 34e-b §4). Читка смонтирована read-only и не была изменена. Предупреждений MkDocs нет (единственное совпадение
  «Warning» в логе — INFO nbconvert про plotly-mimetype, есть и в source-режиме). **`mkdocs build` на выходе режима `repo`
  проверен здесь впервые** (в 34e-b/c запускался только `build_site.py`), а CI его выполняет.
- `python site/build_site.py` (source-режим, Docker, `SITE_BUILD_DIR=/tmp/site_build_src` — чтобы не трогать `site_build/`,
  который обслуживает запущенный на хосте стенд `lectorium-stand`) → rc 0: `lessons: 24`, `playbook pages: 5`,
  `bank pages: 9`, `env: lessons 24, slides 494`.
- Docker `python -m pytest tests/test_ENV53.py tests/test_ENV01.py -q -m "not slow" -p no:cacheprovider` → **29 passed in
  76.57s**, rc 0. Хост (`.venv-tests`): `pytest tests/test_ENV53.py -q` → **4 passed in 0.14s**.

## 4. Тесты `tests/test_ENV53.py`

| Код | Инвариант | Проверка |
|---|---|---|
| WF1 | Клон читки без секретов; каталог клона = `--reader`; чекаут источника — разреженный, только код стенда | URL AITH-2027, `--depth 1`, `--branch main`, `core.autocrlf=false` в команде клона; в шаге клона нет URL приватного источника; в файле нет `secrets.`; `sparse-checkout ⊇ {site, env, practice-kit/kit}`, cone-mode; порядок checkout → clone → build |
| WF2 | Единственная сборка — `build_site.py --source repo --reader <dir>` | ровно один шаг с `build_site.py`, команда совпадает с regex, `<dir>` = каталог клона; ни одного вызова без `--source repo`; нет `--source source` |
| WF3 | Публикация сохранена | `configure-pages → upload-pages-artifact(site_out) → deploy-pages` в job `deploy` с `needs: build`; `mkdocs build … site_build/mkdocs.yml` после сборки; permissions равны `contents: read, pages: write, id-token: write` |
| WF4 | Триггеры | `push.branches ⊇ {main, autonomous-merged}`, `push.paths ⊇ {site/**, env/**, practice-kit/kit/**, workflow}`, есть `workflow_dispatch` |
| RD1 | README кита | раздел «Репозиторий читки», три команды, флаги `--no-push/--branch/--keep-temp`, `export.json`/`course-export/1`/`export.toml`, sha256, `Publish <source.commit>`, `--source repo`, `Run workflow`; коды 0/1/2 одной строкой; «лишних» в абзаце `verify`; нет устаревшего «Экспорт по манифесту (34e) не входит» |

Детекторы (17 мутаций workflow): убрать `--source repo`; добавить вторую сборку `python site/build_site.py` (из исходников);
`--source source`; `--reader ../reader`; URL → приватный источник; убрать `--depth 1`; убрать `core.autocrlf=false`; добавить
`${{ secrets.READER_TOKEN }}`; убрать `practice-kit/kit` из sparse; `cone-mode: false`; убрать `autonomous-merged`; убрать
`env/**` из paths; убрать `workflow_dispatch`; убрать `configure-pages`; `path: site_build`; `id-token: read`; убрать
`needs: build` — каждая даёт непустой `problems()` с кодом своего инварианта; на текущем файле `problems() == []`.
README: без раздела / без кодов / без «лишних» / со старой фразой — красные.

## 5. Белый список `tests/test_ENV01.py` (файл не менялся)

`test_ENV01E_diff_within_whitelist` сравнивает base..HEAD; после коммита увидит новые файлы. `practice-kit/README.md` покрыт
строкой `^practice-kit/`; для остальных добавить в `ALLOWED_RX` (рядом с блоком ENV-34e):

```python
    # ENV-53 (CI/Pages собирают сайт из репозитория читки; README кита): workflow, тест и отчёт кодера.
    r"^\.github/workflows/pages\.yml$",
    r"^tests/test_ENV53\.py$",
    r"^reports/coder-ENV-53\.md$",
```

## 6. Что осталось владельцу/форману

1. **Настройки Pages:** Settings → Pages → Source = «GitHub Actions» (прежний workflow уже деплоил через `deploy-pages`;
   проверить, что не сброшено), environment `github-pages` существует.
2. **Первый прогон:** после push ветки `autonomous-merged` (workflow-файл меняется → `paths` пропустит запуск) или вручную
   Actions → «Сайт курса» → Run workflow → ветка `autonomous-merged` (или `gh workflow run pages.yml --ref autonomous-merged`).
   Default-ветка репозитория — `main` (`refs/remotes/origin/HEAD`), поэтому список Actions показывает workflow с `main`, а
   запуск с `--ref autonomous-merged` возьмёт новый файл. Если нужен и автозапуск с `main` — смержить туда `pages.yml`.
3. **Связка «публикация → сайт»:** после каждой `python site/publish_reader.py …` запускать workflow вручную. Автоматизация
   (`repository_dispatch`/`schedule`) не сделана сознательно: требует токена в паблишере (сейчас stdlib+git) или лишних
   пересборок (34e-c §5, п. 3).
4. **Идентификатор ENV-53 в бэклоге занят:** в `IMPROVEMENT-BACKLOG.md` `ENV-53` — инвариант «порядок занятий на главной =
   PLAN.md» (блок ENV-11, строки 1224 и 1274). Задача CI/Pages записи в бэклоге не имеет. Форману — завести запись с
   однозначным ID (или подтвердить этот) и обновить статус/`docs/PROGRESS.md`. В коммите и отчёте использован ID из постановки.
5. **Фигуры практик** (34e-c §6) не чинились: в читке у практик нет фигур, поэтому слайдов 492.
6. **Sparse-checkout как защита:** если `build_site.py` в режиме `repo` начнёт читать из источника что-то вне `site/**`,
   `env/**`, `practice-kit/kit/**`, CI упадёт на отсутствующем файле — это срабатывание ENV-163, а не баг; расширять
   `sparse-checkout` и `paths` вместе.
7. **Временные объекты проверки** (`%TEMP%\env53`: клон, разреженный worktree, логи `docker-sim.log`, `mkdocs.log`,
   `docker-pytest.log`) и worktree `git worktree` — удалены после коммита.
