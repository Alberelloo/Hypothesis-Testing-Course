# ENV-09e rekey (манифесты лекций под финальный `tool_sha256`) — отчёт кодера

**Задача:** 17 лекций стали STALE из-за нового `tool_sha256` (`figures/runner.py` — `e643b2a`,
`figures/heavy.json` — `44c4ac6`). Обновить манифесты **только если байты фигур не меняются**.
Правило кэша — [ADR 0036](../docs/decisions/0036-course-refresh-figures.md) D3, `figures/build.py` (`_cache_key`, `--verify`).
Предыдущий rekey — [coder-ENV-09d4.md](coder-ENV-09d4.md); причина — [coder-ENV-09e.md](coder-ENV-09e.md), «Что осталось», п. 2.

**Коммит:** `fa4035a` `ENV-09e-fix: финальный rekey манифестов (фигуры побайтно те же)` — 17 файлов,
34 вставки / 34 удаления, только `figures/l01…l17/manifest.json`.

## Итог

| Занятие | До | Прогон, с | Файлов SVG/PNG | Байт | После |
|---|---|---|---|---|---|
| l01 | STALE (tool_sha256, cache_key) | 220.1 | 28 | 3 121 813 | OK |
| l02 | STALE (tool_sha256, cache_key) | 488.3 | 34 | 1 790 600 | OK |
| l03 | STALE (tool_sha256, cache_key) | 54.1 | 20 | 1 307 544 | OK |
| l04 | STALE (tool_sha256, cache_key) | 644.6 | 18 | 481 205 | OK |
| l05 | STALE (tool_sha256, cache_key) | 436.3 | 20 | 1 477 067 | OK |
| l06 | STALE (tool_sha256, cache_key) | 56.0 | 14 | 1 858 269 | OK |
| l07 | STALE (tool_sha256, cache_key) | 42.1 | 10 | 615 596 | OK |
| l08 | STALE (tool_sha256, cache_key) | 96.1 | 34 | 810 588 | OK |
| l09 | STALE (tool_sha256, cache_key) | 174.1 | 14 | 1 471 536 | OK |
| l10 | STALE (tool_sha256, cache_key) | 1259.2 | 0 (plotly) | 0 | OK |
| l11 | STALE (tool_sha256, cache_key) | 120.1 | 8 | 234 515 | OK |
| l12 | STALE (tool_sha256, cache_key) | 432.3 | 28 | 2 518 671 | OK |
| l13 | STALE (tool_sha256, cache_key) | 938.7 | 34 | 1 919 475 | OK |
| l14 | STALE (tool_sha256, cache_key) | 204.1 | 4 | 682 438 | OK |
| l15 | STALE (tool_sha256, cache_key) | 360.2 | 26 | 629 662 | OK |
| l16 | STALE (tool_sha256, cache_key) | 64.2 | 12 | 567 026 | OK |
| l17 | STALE (tool_sha256, cache_key) | 154.0 | 38 | 765 323 | OK |
| **Σ лекции** | 17 STALE | 5744.5 | **342** | **20 251 328** | **17 OK** |
| p1 … p7 | OK (ключ уже `742322de…`) | — | — | — | OK (не трогали) |

Числа файлов, байтов и секунд — из `compare.json` / `refresh/_summary.json` (вывод `cmp.py bytes`, `table.py`).
Семь строк «Σ лекций» из ENV-09d4 (л01–л09, л11, л14–л17: 280 файлов, 15 813 182 байта) совпадают с этой таблицей
файл в файл; добавились л12 (28 файлов) и л13 (34 файла), которых в ENV-09d4 не было — они были OK на прежнем ключе.

## 1. Причина STALE — по компонентам ключа, а не по сообщению

`cmp.py stale` сверяет каждое поле манифеста с текущим значением функций `build.py` (`_env_hashes`, `_cache_key`, `_docker_id`):

- у всех 17 лекций расходятся **ровно** `tool_sha256` (`0e67144e0d87f553…` → `742322deeb73a050…`) и производный `cache_key`;
- `notebook_sha256`, `requirements_sha256`, `docker_image_id` (`sha256:b1d2e44f7ecb…`) — совпадают во всех 24 манифестах;
- p1…p7 — расхождений нет (`tool_sha256` уже `742322de…`).

## 2. Может ли `build.py` обновить ключ без перегенерации — нет

`build.py` знает два пути: `_manifest_ok(manifest, key)` истинен → «cache hit, прогон пропущен» (строки 244–247);
ложен → `docker run … runner.py` с `--out /work/figures/<slug>` (строки 249–281), т. е. перезапись артефактов.
Ветки «ключ обновить, файлы не трогать» в коде нет, поэтому применён способ ENV-09d4: чистый прогон в scratch со сверкой байтов.

## 3. Метод: чистый прогон в scratch + побайтовая сверка

- Команда `docker run` собрана **функциями `build.py`** (`_env_hashes`, `_cache_key`, `_docker_id`, `_find_lesson`, `_slug`,
  `DOCKER_IMAGE`) — та же команда, что строит `main()`, с двумя отличиями: `--out /work/reports-local/_env09e-rekey/refresh/<slug>`
  (в `figures/<slug>/` ничего не пишется) и `--cell-timeout 900` (доказательный прогон, как для л10 в ENV-09d4:
  лимит ожидания на байты фигур не влияет; официальный 300 с под нагрузкой обрезал бы л10/л04).
- Прогоны шли в пуле из 5 контейнеров (на хосте 15,7 ГБ RAM, свободно 2–4 ГБ; 17 ядер одновременно не размещаются),
  первыми — самые долгие л10, л13, л02, л15, л01. Все 17 завершились с rc=0; `CELL ERROR` и `NotebookTimeout` в логах — 0.
  Единственный traceback — служебный поток heartbeat ядра ipykernel в логе л02 (`heartbeat.py::_bind_socket`), к ячейкам отношения не имеет.
- Сверка (`cmp.py bytes`, занятие OK только при одновременном выполнении):
  1. набор файлов SVG/PNG в `figures/<slug>/` = имена из старого манифеста = имена из манифеста прогона = файлы в scratch;
  2. каждый файл побайтно равен файлу прогона (`filecmp.cmp(shallow=False)` + независимый sha256 обоих);
  3. sha256 на диске = `light_sha256`/`dark_sha256` старого манифеста = записи манифеста прогона;
  4. список `figures` (cell, light, dark, оба sha256, format) и поля `slug`, `lesson`, `notebook_sha256`,
     `requirements_sha256`, `docker_image_id` равны; отличается только `tool_sha256`;
  5. в файле манифеста старые hex `tool_sha256` и `cache_key` встречаются ровно по одному разу.
- **Стоп-условие не сработало ни разу:** 17/17 — SAME, расхождений байтов нет.

## 4. Переклейка

`rekey.py --apply` (после dry-run) заменяет в файле манифеста **ровно две hex-строки**: старый `tool_sha256` → новый,
старый `cache_key` → новый (ключ пересчитан функциями `build.py`, а не взят из лога прогона). Файл не перезаписывается:
EOL сохранён (CRLF — л01–л06, л09; LF — остальные; `git ls-files --eol` до и после одинаков),
`git diff --numstat` = 2 / 2 на каждый из 17 файлов. Дополнительно проверено: каждый манифест байт-в-байт равен
`json.dumps(m, ensure_ascii=False, indent=1) + '\n'` с тем же EOL — то есть тому, что записал бы `build.py` после прогона.

## 5. Проверки после коммита `fa4035a`

- `python figures/build.py --lesson <24 занятия> --verify` → **STALE 0, OK 24**, rc=0 у всех (до: STALE 17, OK 7).
- `python site/build_site.py` → rc 0 до и после коммита: `lessons: 24`, `env: lessons 24, slides 494` (slides не изменился).
- Docker `course-tests:latest` (`sha256:b1d2e44f7ecb…`): `python -m pytest tests/test_ENV01.py tests/test_ENV09.py -q -m "not slow"`
  → **36 passed, 1 deselected**, rc 0. `test_V5::test_inv_5_test_b07c_green_on_head` в эту команду не входит (известный красный — окружение).

## Бюджет и что осталось

- Время: старт 22:29, коммит и проверки — 22:58 (≈ 29 мин при бюджете 25). Критический путь — сами прогоны:
  л10 1259 с и л13 939 с в пуле из 5; сумма времён прогонов 5744 с. Сжать без снижения пула нельзя (RAM), с lowered pool — дольше.
- Открытый вопрос 3 ADR 0036 (пересчёт порога D4 после блоков c–d) — не меняется: байты фигур и порог те же.
- Любая следующая правка `figures/runner.py`, `figures/heavy.json`, `figures/restyle.py`, rc, стиля или `tests/exec_helpers.py`
  снова сделает 24 манифеста STALE — это правило D3, а не дефект.
- Этот отчёт вне коммита `fa4035a` (граница «только `figures/**`»); вспомогательные скрипты, логи и scratch-прогоны —
  в игнорируемом `reports-local/_env09e-rekey/` (`orchestr.py`, `cmp.py`, `rekey.py`, `table.py`, `refresh/<slug>/`, `logs/`).

## Границы

Изменены только `figures/l01…l17/manifest.json` (по две строки) и этот отчёт. Не тронуты: ноутбуки, SVG/PNG (перезапись
не требовалась — байты совпали), `env/**`, `tests/**`, `site/build_site.py`, `ai-track/`, `figures/*.py`, `figures/heavy.json`, часы.
Чужие незакоммиченные файлы в дереве (`env/css`, `env/js/*`, `env/presenter.html`, `tests/test_ENV14.py`, `docs/design/*`) не трогал и не коммитил.
