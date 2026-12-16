# ENV-34e: стенд читает материалы читки из публичного репозитория по `export.json`

> Задача ENV-34e (бэклог, M). Опирается на `specs/ENV-34.md` §E (E1–E6) и §D, ADR 0043 (D7), ADR 0044.
> Ревизия 1 от 2026-12-16. Новые инварианты — **ENV-159…ENV-165** (свободны на `261975a`). Код — не эта задача.

## Зачем

Публичный репозиторий читки `Alberelloo/Design_and_Analysis_of_Experiments-AITH-2027` сейчас содержит **снимок рабочей
ветки** (курс, `docs/`, `tests/`, `practice-kit/`, генераторы, отчёты), а `export.json` в нём нет. Стенд («Лекторий» и
MkDocs в `site/build_site.py`) читает каталог курса, `figures/`, `PLAN.md` и `practice-kit/`. Нужно: команды кита
`export`/`verify`, стенд, читающий только репозиторий читки, и публикация в AITH-2027 импортом. Формат — `course-export/1`
из §E; истина и внутренности в публичный репозиторий не попадают.

## Границы

- **Входит (34e-a):** `export`/`verify` в ките, `practice-kit/export.toml`, записи ревью, схема `export.json`.
- **Входит (34e-b):** режим стенда `--source repo`: `site/build_site.py` и `env/build.py` читают только репозиторий читки.
- **Входит (34e-c):** публикация экспорта в AITH-2027 (SHA-256, импорт), проверка клона и переключение CI/Pages.
- **Не входит:** переписывание курса и практик (34c), `figures/build.py`, `env/practice.py`, UI чтения и ядра, `ai-track/**`.
- **Запрещено:** читать стендом материалы исходников (`1. Дизайн…/`, `practice-kit/{skeletons,cases,domains,out}`, `figures/`,
  `PLAN.md`); рукоправка репозитория читки вне экспорта; истина, ключи закрытых вариантов, генераторы, `student/`, `*.py`,
  внутренние отчёты в экспорте; время и абсолютные пути в `export.json`; новые зависимости (kit — stdlib; `verify` — stdlib).

## Требуемый результат

### A. Команды кита

```
python -m practice_kit export --out <dir>      # собрать репозиторий читки в пустой/новый каталог
python -m practice_kit verify <dir>            # проверить копию репозитория читки по export.json (без исходников)
```

- Новый модуль `practice-kit/kit/export.py`; команды — в `kit/__main__.py`; описание — `practice-kit/README.md`.
  Коды: **0** — успех; **1** — ошибка экспорта/проверки (каждая запись — путь и причина); **2** — неверное использование.
- Вход `export`: `practice-kit/export.toml` (схема `course-export-config/1`: `course`, `reader_repo`, `[[practice]]`
  `lesson`/`case`/`version`), каталог курса, `figures/`, кит; отслеживаемые исходники должны быть без изменений
  (`git rev-parse HEAD`). `--out` — только несуществующий или пустой каталог; чужие файлы не трогаются.
- Практики: для каждой записи `export.toml` выполняется детерминированная сборка `build` во временный каталог (без сети,
  без модели); `review.reviewer` берётся из закоммиченной записи `practice-kit/reviews/<case>@<version>.json`
  (`schema`, `case`, `version`, `reviewer`, `notebook_sha256`). Нет записи, пуст `reviewer` или hash ноутбука не совпал —
  `export` rc 1, комплект не экспортируется (предохранитель г). Принятый сид — из манифеста сборки.
- `export.json` (схема `course-export/1`): `source{repo, commit, kit_sha256}`, `docs[{path, sha256}]`,
  `items[{kind: lecture|practice|bank, id, version, path, files[{path, sha256}], practice{skeleton{id, version, sha256},
  case{id, version, sha256}, dgp{id, sha256}, seed, llm{model, prompt_sha256}|null, review{reviewer}}}]`.
  `commit` — SHA-1 HEAD источника; `kit_sha256` — sha256 по отсортированным строкам `<posix-путь>\n<sha256>` всех файлов
  `practice-kit/**` (кроме `out/`, `__pycache__`, `*.pyc`); `files[].path` — от корня репозитория читки. `docs`: `README.md`
  и `lectures/README.md` (иначе ENV-145 «все файлы» невыполним — см. «Что спорно»). Ключи и массивы — в фиксированном
  порядке, пути POSIX, `ensure_ascii=False`, `indent=1`, LF, финальный перевод строки; времени и абсолютных путей нет.
- `verify <dir>`: читает только `<dir>` (плюс `git`, если есть `.git`), не импортирует материалы кита. Проверяет: JSON и
  схему; `source{repo,commit,kit_sha256}` и `docs` (формат; если `.git` есть — `source.commit` в сообщении последнего
  коммита `Publish <commit>`); уникальность `id`; `path` по виду (`lectures/<NN>`, `practices/<ПN>`, `bank/…`);
  каждый файл из `items`/`docs` существует и совпал по sha256; **лишних** файлов вне манифеста нет (кроме `.git/` и самого
  `export.json`); `review.reviewer` непуст, `seed` — одно целое, хеши `skeleton`/`case`/`dgp` — 64 hex; запрещённые пути и
  ключи (ниже); нет абсолютных путей, `..`, `\\`, дат/времени в `export.json`. Любое нарушение — rc 1 с путём и причиной.
- Выход `export`: `README.md`, `export.json`, `lectures/README.md`, `lectures/<NN>/…`, `practices/<ПN>/…`, `bank/*.md`.
  Сборка воспроизводима: два экспорта одних и тех же исходников в одном окружении совпадают побайтно, включая `export.json`.

### B. Структура репозитория читки и состав

```
README.md            # «что здесь, как читать»; пишет export (шаблон кита), не снимок исходного README
export.json          # единственный указатель состава
lectures/README.md   # обзор курса и «Порядок прохождения» — снимок README курса (нужен стенду)
lectures/<NN>/       # lecture.ipynb, README.md, assets/**, data/**, playbook/**, figures/**
practices/<ПN>/      # practice.ipynb, README.md занятия, data/**, figures/**
bank/*.md            # разминки курса (index.md первым)
```

- `lectures/<NN>/` — снимок папки занятия без изменений: `lecture.ipynb`, `README.md`, `assets/**`, `data/**`, `playbook/**`
  и `figures/<slug>/**` из корня исходников (с `manifest.json` фигур). Исключаются `*.py` (генераторы), `truth*`,
  `data/manifest.json`, `.ipynb_checkpoints`, `__pycache__`.
- `practices/<ПN>/` — из комплекта раздела D (пересобранного `build`): `practice.ipynb`, `data/*` **без** `truth.json`;
  `README.md` занятия — снимок из каталога курса; `figures/<slug>/**` — если есть и sha256 ноутбука в манифесте фигур
  совпал с экспортируемым (иначе `export` rc 1: фигуры устарели). Не входят: `student/`, `numbers.*`, `report.md`,
  `rubrics.md`, `manifest.json`, `data/truth.*`, `*.py`, закрытые варианты/другие сиды.
- `bank/*.md` — все файлы `bank/` курса. В `items` — по одному item на файл (`id` — имя без `.md`, `path` — `bank/<файл>`).
- Не входят в экспорт нигде: `practice-kit/**`, `site/**`, `env/**`, `tests/**`, `reports/**`, `docs/**`, `PLAN.md`,
  `ai-track/**`, `figures/` целиком (только скопированные `figures/<slug>/` внутри items), `README.md` курса в корне.
- Атрибуты: `kind=lecture` — `id` = `01`…`17`; `kind=practice` — `id` = `П1`…`П7`; `version` = 1 для лекций/банка и версия
  кейса для практики. Порядок `items`: лекции по номеру, практики по номеру, банк (`index` первым, далее по имени).

### C. Стенд (E3)

- `site/build_site.py` получает `--source source|repo` и `--reader <dir>` (или `COURSE_READER_DIR`). По умолчанию до
  34e-c — `source` (текущее поведение и тесты не ломаются); `repo` — новая ветка, на неё переводятся CI/Pages в 34e-c.
- В режиме `repo` стенд **сначала** вызывает `verify` по `<dir>` (импорт кода из `practice-kit/kit/export.py`), при
  ошибке — rc 1 и бандл не собирается; затем строит тот же бандл «Лектория» и сайт.
- Читает только: `export.json`, `README.md` (главная), `lectures/README.md` (страница курса и блоки M1–M7 из раздела
  «Порядок прохождения» — вместо `PLAN.md`), notebooks/README/data/playbook/assets из `lectures/**` и `practices/**`,
  `bank/**`, `figures/**` внутри item-каталогов. `env/build.py` получает корень фигур на item (а не `<repo>/figures`).
  Заголовки, часы, паспорта, `metadata.practice` — как раньше, из README и ноутбуков.
- Ссылки на занятия и Colab/«Исходник» переписываются в страницы стенда и в URL **репозитория читки**, не приватного
  источника; `rel`-пути источника не используются.
- Ядро интерактива и фигуры не меняются: чтение по-прежнему статично, кадры `interact` — из `figures/` item; нет фигур —
  поведение как сейчас (сохранённый вывод). `figures/build.py` стендом не вызывается.
- Режим `source` остаётся до 34e-c и как отладочный; после переключения — регрессия по существующим тестам сайта.

### D. Миграция, совместимость и публикация

- Сейчас: сайт и «Лекторий» собираются из исходников (`python site/build_site.py`), публичный репозиторий — снимок
  ветки (`main` `7df6855…`, SHA-256), `export.json` в нём нет. До 34e-c публичный репозиторий не обновляется.
- 34e-c: `export --out <tmp>` → `verify` → чистая импорт-публикация в SHA-256 репозиторий (один коммит
  `Publish <source.commit>`, `git init --object-format=sha256`; `main` заменяется целиком, старый снимок исчезает).
  Публичный репозиторий = каталог экспорта: `export.json` и `README.md` в корне, материалов вне дерева из §B нет.
  Скрипт публикации — `site/publish_reader.py` (stdlib + git), локальный путь/URL remote — параметр.
- После публикации: клон AITH-2027 → `verify` rc 0 → `python site/build_site.py --source repo --reader <клон>` rc 0;
  CI/Pages переводится на клон публичного репозитория (доступ на чтение), `--source source` остаётся локально.
  Исходный репозиторий и копия практики в курсе (ENV-139) не меняются.

### E. Безопасность и E5

- В экспорт не попадают: `data/truth.*`/`truth*`, ключи и манифесты закрытых вариантов (другие сиды/кейсы), `*.py`
  (генераторы, эталоны, kit), `student/`, `numbers.*`, `report.md`, `manifest.json` сборки, ADR/отчёты/тесты.
- Детектор в `verify`: путь, совпавший с `(^|/)truth([._-]|$)`/`*closed*`/`*.key`, `*.py`, `student/`, `practice-kit/`,
  `docs/decisions/`, `reports/`, — rc 1 с причиной; в `export.json` запрещены ключи `seed_search`, `seed_stability`,
  `variants`, `closed`, `truth*`. Отрицательный контроль: подсаженные `practices/П2/data/truth.json` и манифест
  закрытого сида красны; положительный — чистый экспорт зелёный.

## Критерии приёмки

1. `export`/`verify` работают по §A, коды возврата и диагностика — путь+причина; `python -m practice_kit validate --all`
   и существующие тесты 34a–34d зелёные.
2. Экспорт из чистого клона воспроизводим побайтно (ENV-160); `verify` ловит подмену, лишний и пропавший файл (ENV-161).
3. В репозитории читки только материалы §B, без истины/генераторов/внутренностей (ENV-162, ENV-164).
4. Стенд `--source repo` собирает сайт и «Лекторий» на копии кода стенда и репозитория читки **без исходников**;
   `verify`-ошибка останавливает сборку (ENV-163). `--source source` по-прежнему rc 0; `python site/build_site.py` rc 0.
5. Публичный AITH-2027 обновлён экспортом: в корне `README.md`, `export.json`, `lectures/`, `practices/`, `bank/`,
   источник/тесты/отчёты/генераторы отсутствуют; клон проходит `verify` (ENV-165); CI/Pages читают репозиторий читки.
6. Тесты на каждый инвариант ENV-159…165 с логами; обновлены `practice-kit/README.md`, `docs/PROGRESS.md`,
   `IMPROVEMENT-BACKLOG.md`; коммиты с ID задачи.

## Инварианты для тестов

| № | Тип | Инвариант | Тест |
|---|---|---|---|
| ENV-159 | структурный | `export.json` соответствует `course-export/1`: `source{repo,commit,kit_sha256}`, `docs`, `items` с обязательными полями; `id` уникальны, `path` по виду, хеши — 64 hex; все файлы репозитория перечислены в `items`/`docs` и наоборот; в `export.json` нет абсолютных путей, `..`, времени/дат; `practice.review.reviewer` непуст | `test_env159_export_schema` |
| ENV-160 | исполняемый (slow) | Два `export` из одного коммита в одном окружении в два пустых каталога дают побайтно одинаковые деревья (включая `export.json`); изменение исходника меняет `source.commit`/хеши, но не создаёт никакого времени | `test_env160_export_reproducible` |
| ENV-161 | структурный | `verify`: чистый экспорт rc 0; изменённый байт, лишний файл, пропавший файл, неверный sha256, пустой/отсутствующий reviewer, неверный `source.commit` (при `.git`), абсолютный путь и дата в `export.json` — rc 1 с путём и причиной; без исходников verify работает | `test_env161_verify_catches_tampering` |
| ENV-162 | структурный | E5: в экспорте нет `truth*`, `student/`, `numbers.*`, `report.md`, `manifest.json` сборки, `*.py`, `practice-kit/`, ADR/отчётов; подсаженные `practices/П2/data/truth.json` и манифест закрытого сида — `verify` rc 1; закрытые сиды/кейсы в `export.json` отсутствуют | `test_env162_export_has_no_truth_or_internals` |
| ENV-163 | исполняемый | Стенд `--source repo` на копии кода стенда и репозитория читки без каталога курса, материалов `practice-kit/{skeletons,cases,domains,out}`, `figures/` и `PLAN.md` собирает сайт и бандл (rc 0) с тем же набором занятий/слайдов, что в репозитории читки; аудит открытых путей — только код стенда и репозиторий читки; подмена файла → `verify` rc 1 и сборка rc 1; `--source source` rc 0 | `test_env163_stand_reads_only_reader_repo` |
| ENV-164 | структурный | Состав экспорта полон: все лекции (17), практики (7) и файлы банка из исходников присутствуют; ноутбуки/README/assets/data/playbook лекций побайтно равны снимку; `practice.ipynb` и `data/*` практик равны манифесту сборки; фигуры включены; лишних файлов нет | `test_env164_export_composition` |
| ENV-165 | структурный | **(34e-c)** Публикация: в корне AITH-2027 только `README.md`, `export.json`, `lectures/`, `practices/`, `bank/`; нет каталога курса, `practice-kit/`, `docs/decisions/`, `tests/`, `reports/`, `PLAN.md`; клон проходит `verify`; последний коммит — `Publish <source.commit>`; локальный SHA-256 remote в тесте | `test_env165_public_reader_repo_is_export` |

## Декомпозиция

| Задача | Содержание | Оценка | Зависит от |
|---|---|---|---|
| **ENV-34e-a** | `kit/export.py` (`export` + `verify`), `practice-kit/export.toml`, записи `practice-kit/reviews/<case>@<version>.json` для 7 практик, README кита; тесты ENV-159…162, 164 | M (2–4) | ENV-34b, сборки 7 практик (34c) |
| **ENV-34e-b** | `--source repo` в `site/build_site.py`, адаптер `modules`/Lesson, фигуры и блоки из репозитория читки, переписывание ссылок/Colab на репозиторий читки; тест ENV-163; режим `source` сохранён | M (2–4) | ENV-34e-a |
| **ENV-34e-c** | `site/publish_reader.py`, публикация экспорта в AITH-2027 (SHA-256, чистый импорт), проверка клона, переключение CI/Pages; тест ENV-165 | S–M (1–3) | ENV-34e-b, все 7 практик, доступ к публичному репозиторию |

## Риски и что спорно

1. **SHA-1 источника ≠ SHA-256 публичного репозитория.** `git push`/`merge` невозможны: публикация — чистый импорт
   одним коммитом (замена `main`). `source.commit` — только провенанс в `export.json` и сообщении коммита; историю
   источника в публичном репозитории проверить нельзя. Подтвердить у заказчика, что история `main` = один коммит на публикацию.
2. **Где `export.json`.** В корне публичного репозитория; на следующей публикации текущий снимок ветки (курс, `docs/`,
   `tests/`, `practice-kit/`, генераторы) удаляется целиком. До 34e-c публичный репозиторий противоречит ADR 0044 —
   промежуточный экспорт не публиковать.
3. **`docs` в `course-export/1`.** §E перечисляет только `source` и `items`, но ENV-145 требует «все файлы»; README и
   обзор курса предлагается держать в `docs[{path, sha256}]` (схема остаётся `course-export/1`). Если ревизия §E не
   принимает — README вне манифеста и verify его не проверяет (хуже). Решить до 34e-a.
4. **Провенанс ревью.** `review.reviewer` сейчас есть только в игнорируемых `practice-kit/out/*/manifest.json`; из коммита
   его не восстановить. Нужны закоммиченные записи `practice-kit/reviews/<case>@<version>.json` со sha256
   отревьюированного ноутбука; реальный LLM-ревью (34d) ещё впереди.
5. **Фигуры и кадры практик.** §D их не порождает; после замены практики (34c) `figures/<slug>/manifest.json` устареет —
   нужна перегенерация `figures/build.py`, иначе `export` rc 1. Без фигур чтение практик теряет предрасчитанный интерактив.
6. **Ссылки в снимках README** ведут на приватный GitHub-источник; стенд их переписывает, но читатель на GitHub увидит
   битые ссылки. «Снимок без изменений» и чистые ссылки конфликтуют: предложение — снимок как есть, ссылки чинит стенд.
7. **Окружение сборки.** Воспроизводимость практик — в одном окружении (numpy); другая версия даст другие байты, окружение в `export.json` не хранится.
8. **Блоки M1–M7** стенд берёт из `lectures/README.md` («Порядок прохождения»), а не из `PLAN.md`; смена формата README ломает блоки на главной.

## План изменений по файлам

- Новые: `practice-kit/kit/export.py`, `practice-kit/export.toml`, `practice-kit/reviews/<case>@<version>.json` (7),
  `tests/test_ENV34e.py`, в 34e-c — `site/publish_reader.py`.
- Правки: `practice-kit/kit/__main__.py`, `practice-kit/README.md`, `site/build_site.py`, `env/build.py` (режим `repo`),
  `.github/workflows/pages.yml` (34e-c), `docs/PROGRESS.md`, `IMPROVEMENT-BACKLOG.md`.
- Не меняются: занятия и ноутбуки курса, `practice-kit/{skeletons,cases,domains}`, `kit/build.py`, `kit/dgp.py`,
  `env/practice.py`, `figures/build.py`, существующие тесты и инварианты.
