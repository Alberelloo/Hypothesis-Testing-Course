# Отчёт кодера VIS-09a — тесты VIS-25 (спека 09a полна) и VIS-26 (границы 09a)

**Задача:** VIS-09a (закрытие 09a: тесты, белый список, README, отчёт). **Спека:** `specs/VIS-09.md` (VIS-25, VIS-26,
«Критерии приёмки 09a», «План изменений (09a)»). **Ветка:** `autonomous-merged`, HEAD до коммита `51f8084`.

## Что сделано

1. `tests/test_VIS09a.py` — 10 тестов (stdlib + pytest, без браузера/сети/docker):
   - **VIS-25**: `test_vis25_spec_exists_and_sections_complete` (разделы «Зачем», «Решения заказчика (2026-12-18)»,
     «Границы», «Факты разведки», «Требуемый результат» (Т.1–Т.7), «Критерии приёмки 09a», «Инварианты»,
     «Математическая корректность», «План изменений (09a)», «Риски», «Что НЕ делается», «Открытые вопросы»);
     `test_vis25_invariants_vis25_to_vis37_listed` (пункты `- **VIS-25**` … `- **VIS-37**` в разделе «Инварианты»);
     `test_vis25_t1_t7_decomposition_pilots_and_vis02_dependency` (Т.1–Т.7; у 09b в строке Т.1 и у 09c через порядок
     Т.1 указана зависимость от VIS-02; пилоты `PILOTS = {'02', '16'}` названы в Т.1 и «Решениях заказчика»; явно
     сказано «09b–09c не начинаются до VIS-02»); `test_vis25_customer_decisions_listed` («Вести» отменены, два вида,
     переключение «Слайды ↔ Чтение» без перезагрузки, переходы «со слайда → в чтение» и «из чтения → на тот же слайд»,
     переход к ячейке этого слайда, код на слайдах не показывается, заметок ведущего нет, печать/PDF не нужна,
     N = 24 px, холст 16:9, presenter/audience не возвращаются); `test_vis25_no_vesti_product_features_are_negated`
     (каждое упоминание «Вести»/окон ведущего/таймера/заметок ведущего/печати/PDF/синхронизации/второго экрана
     отрицается в своём абзаце или заголовке; список «Входит» в «Границах» их не содержит; «Что НЕ делается» их
     перечисляет); `test_vis25_spec_consistent_with_adr0047_d6` (ссылка на ADR 0047 D6; ADR — «принято … ревизия 8»;
     D6: «Вести» не возвращаются, «Слайды», «Слайды ↔ Чтение», «слайд ↔ ячейка», presenter/audience скрыты, ENV-20
     п. 4/ENV-84/ENV-97; строка 6 истории ревизий — 2026-12-18, VIS-09);
     `test_vis25_detector_mutants_section_pilot_dependency_vesti_are_caught` и
     `test_vis25_detector_mutants_adr_d6_are_caught` (мутанты в памяти: снят раздел → красный; удалён пункт 10
     «Решения заказчика» (пилот) → «не назван пилот»; из Т.1 убрана зависимость VIS-02 → красный; «Вести»-функция
     возвращена в «Входит» → красный; абзац с «Вести» без отрицания → красный; D6 без «не возвращаются», без строки 6
     истории, спека без ссылки на ADR 0047 → красный; исходные файлы чисты).
   - **VIS-26**: `test_vis26_task_commits_within_allowed_paths` (коммиты задачи 09a — тема `^VIS-09a?:`, достижимые из
     замороженного конца; в истории обязательны `7fb642d` и `fff3bae`; объединение путей ⊆ `ALLOWED_RX`, путей из
     `FORBIDDEN_RX` нет); `test_vis26_detector_path_after_end_ignored_mutant_in_task_commit_caught` (синтетическая
     история: конец — первый коммит с `tests/test_VIS09a.py`, не HEAD; путь после конца — `VIS-09b: env/js/deck.js` —
     игнорируется, а при диффе до HEAD ловится; чужая тема `VIS-05:` не подхватывается; мутант-реализация
     `env/js/deck.js`, `env/build.py`, ноутбук лекции 02 в коммите `VIS-09a:` ловится `outside_allowed` и
     `in_forbidden`; `VIS09A_END` переопределяет конец: короткий хеш → полный, несуществующий → `None`, не skip).
     `ALLOWED_RX`: `specs/VIS-09.md`, `docs/decisions/0047-visual-language.md`, `docs/decisions/0034-*`,
     `tests/test_VIS09a.py`, `tests/test_ENV01.py`, `tests/README.md`, `docs/PROGRESS.md`, `IMPROVEMENT-BACKLOG.md`,
     `reports/(coder|tester|reviewer)-VIS-09a.md`, `reports/cycles/VIS-09a-*.json`.
2. `tests/test_ENV01.py` — в `ALLOWED_RX` добавлены `^tests/test_VIS09a\.py$`,
   `^reports/(coder|tester|reviewer)-VIS-09a\.md$`, `^reports/cycles/VIS-09a-.*\.json$` (строка `^specs/VIS-09\.md$` уже
   была). `test_ENV01E` проходит.
3. `tests/README.md` — строка `tests/test_VIS09a.py` и фиксация расхождений VIS-26.
4. `reports/coder-VIS-09a.md` — этот отчёт.

Границы соблюдены: `specs/VIS-09.md`, `specs/*.md`, `env/`, `figures/`, `design/`, `course_viz/`, ноутбуки, ADR,
бэклог/PROGRESS и существующие тесты (кроме разрешённого `tests/test_ENV01.py`) не менялись.

## Расхождения со спекой

1. **Формулировка VIS-26 в спеке неприменима буквально.** `specs/VIS-09.md` (VIS-26) определяет границы как
   `git diff --name-only <база 09a> HEAD ⊆ {…}`, база — `15919be`. После 09a прошли VIS-02, VIS-02b, VIS-05, VIS-06,
   VIS-03, VIS-04, VIS-07 и ADR-ревизии, чьи `env/`, `figures/`, `design/`, `course_viz/` в диапазон `15919be..HEAD`
   попадают — дифф до HEAD красный по чужим коммитам. Спека не менялась (архитектор не просил). Реализация проверяет
   именно коммиты задачи 09a: тема `^VIS-09:` / `^VIS-09a:`, каждый коммит против своего родителя
   (`git diff --name-only <sha>^ <sha>`); посторонние коммиты в проверку не входят. Детектор «до HEAD» воспроизведён в
   синтетической истории.
2. **`tests/test_ENV01.py` отсутствует в перечне VIS-26 спеки.** Файл меняет уже коммит `7fb642d` (регистрация
   `specs/VIS-09.md` в белом списке ENV-01E) и меняет закрывающий коммит 09a (новые строки белого списка по заданию).
   Путь включён в `ALLOWED_RX` VIS-26 как учётный для 09a; иначе собственный коммит задачи нарушал бы VIS-26. В
   `ALLOWED_RX` ENV-01E он уже был.

## Заморозка конца VIS-26 — что выбрано и почему

- Конец — **первый коммит, добавивший `tests/test_VIS09a.py`** (`git log --format=%H --diff-filter=A --reverse --
  tests/test_VIS09a.py`), то есть закрывающий коммит 09a; это хеш из истории, не HEAD (HEAD двигают 09b–09c).
- До появления закрывающего коммита (прогон кодера до коммита) конец — **последний коммит с темой
  `^VIS-09:`/`^VIS-09a:`** (сейчас `fff3bae`), тоже хеш из `git log`, не HEAD. Так тест осмыслен и в рабочем дереве до
  коммита (проверяет `7fb642d` и `fff3bae`), и после (добавляет закрывающий коммит).
- Переопределение — переменная `VIS09A_END` (короткий хеш → полный через `rev-parse`; несуществующий — fail, не skip),
  как `ENV68_END` в `test_ENV68.py`.
- Почему не `BOUNDARY..END` одним диффом (как `VIS01_END` в `test_VIS01.py`): между 09a и HEAD стоят коммиты других
  задач, поэтому диапазон от базы 09a до её конца захватывает чужие пути; проверка по коммитам задачи точнее и не
  ослабляет инвариант: реализация (ноутбуки, `env/`, `figures/`, `design/`, `site/`, `course_viz/`, посторонние тесты
  и ADR) в любом коммите темы 09a ловится `FORBIDDEN_RX`/`ALLOWED_RX`.

## Прогоны

Перед Docker проверены утечки: процессов `python -m http.server 8010` (кроме своей оболочки) нет, порт 8765 не
трогался.

```
$ docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest \
    python -m pytest tests/test_VIS09a.py tests/test_ENV01.py tests/test_VIS01.py -q -m "not slow" \
    -p no:cacheprovider -rfEs
....................................................................     [100%]
68 passed in 98.32s (0:01:38)
```

Нативные прогоны (до Docker, для итерации; после Docker — сборка сайта):

```
$ .venv-tests\Scripts\python.exe -m pytest tests/test_VIS09a.py -q -m "not slow" -p no:cacheprovider -rfEs
..........                                                               [100%]
10 passed in 2.07s

$ .venv-tests\Scripts\python.exe site\build_site.py
lessons: 24
playbook pages: 5
bank pages: 9
env: lessons 24, slides 513
rc=0
```

Новых тестов в `tests/test_VIS09a.py`: **10** (VIS-25 — 8, VIS-26 — 2).
