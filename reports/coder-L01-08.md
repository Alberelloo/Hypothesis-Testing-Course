# L01-08 — отчёт кодера

**Спека:** `specs/L01-08.md` v1.0. **Ветка:** `l01-08`, worktree `.course-tools/work/l01-08`.
Только HTC; синхронизация Teacher/student/Lectoria на этом этапе не выполнялась.

## Что сделано

- **Ноутбук 01 — 72 ячейки** (70 → 72: [56] разбита на [56] code A/A, [57] markdown-результат, [58] code
  мощность; старые [57]–[69] → [59]–[71]):
  - [25] удалено ` для параметра $S$`; шаг 3 и формула ДИ сохранены.
  - [38] — 2 абзаца: box с «Здесь аналитический интервал…» + обычный абзац про покрытие/сравнение.
  - [40] — только box (длинный абзац «Разница дикого и парного…» удалён).
  - [44] — 3 абзаца: убрано `, известную из синтетического генератора` и последний абзац «Это один прогон…»;
    абзацы про 5 000/25.59 и 505 000 сохранены.
  - [46]/[50] — `**Алгоритм:**`; [48]/[52] — ровно один box-абзац с фактом накрытия 50.00/40.00.
  - [53] `l01-04-ab-text` — точный текст §5.6.1: кейс/метрика/фраза «Мы восстановим…», отдельный
    «Генератор:» из 3 bullet-пунктов, `**Как считаем:**`, два top-level bullet `- **Эффект и доверительный
    интервал**` и `- **p-value**` с вложенными `ol` (3 и 4 шага) и `ul`; «Рандомизируем…» удалён.
  - [54] `l01-04-ab-calc` — только `metadata.lecture.code='show'`; source/вывод/1 PNG не менялись.
  - [55] `l01-04-ab-verdict` — удалён абзац «На рисунке слева…»; box сохранён; отдельный абзац-заголовок
    `**Проверка валидности критерия.**`, вводная фраза, 2 bullet-пункта (5%/α=0.05/80%), финальный абзац.
  - [56] `l01-08-ab-aa` — code только A/A, `R = 1000`, `n_aa=2000`, `B_aa=400`, `default_rng(42)`, `show`;
    фактический stdout: `Доля p-value < 0.05: 0.045`, `Доля 95% ДИ, не накрывших 0: 0.046`.
  - [57] `l01-08-aa-result` — один markdown-абзац с фактическими 0.045/0.046, R=1000.
  - [58] `l01-08-ab-power` — code только мощность, `R_pow = 1000`, `n_pow=2000`, `B_pow=400`,
    `default_rng(43)`, `show`; фактический stdout: `Доля p-value < 0.05: 0.891`,
    `Доля 95% ДИ, не накрывших 0: 0.912`.
  - [59] `l01-04-when` — один абзац «**Мощность (A/B с эффектом).**» с 0.891/0.912, затем
    `### Какой бутстреп когда применять` и точная таблица из 8 строк (удалена только A/B-строка).
  - Мини-демо [61]–[71] не менялось.
- **Тесты/реестры:** новый `tests/test_L01_08.py` (INV-L0108-01…08); `tests/conftest.py` — session-фикстура
  `l01_executed` (один прогон ноутбука на pytest-сессию); актуализированы `tests/test_L01_04.py`,
  `tests/test_L01_06.py`, `tests/test_L01_07.py` (slow-тесты используют `l01_executed`);
  `tests/test_P1_06.py` — суммы `1282`/`343`; `tests/p106_registry.json` (72 cells, only_removed=23,
  changed `[25,38,40,44,46,48,50,52,53,55,56,57,58,59]`, visible_sha256 пересчитан, total_visible=1753);
  `tests/l0104_registry.json` (72 cells, notebook_meta_sha256; `ported_outputs` без изменений);
  `tests/test_ENV01.py` — whitelist-расширение L01-08. `env/*`, ADR, README, `test_ENV40.py`,
  `test_AI_core_untouched.py`, `test_V1.py`, `test_ENV26.py`, `test_L01_01.py` не менялись.

## Команды и фактические результаты

Все прогоны — с `TEMP/TMP/TMPDIR` внутри `site_out/L01-08`; AI-core — с `--basetemp` на коротком subst-пути
внутри `site_out`.

| Команда | rc | Результат |
|---|---:|---|
| перевыполнение (`execute_notebook(..., backend=None, lesson='01')`) | 0 | 72 ячейки, **233.1 с**, 0 error; stdout [56]: 0.045/0.046; [58]: 0.891/0.912; 2 PNG double, 1 PNG ab-calc |
| `python site/build_site.py` | 0 | 24 занятия, 503 слайда; l01 — 72 ячейки, 21 слайд, `frames`=0 |
| `python env/build.py --check` | 0 | «Итог: 24 из 24 ok» |
| `pytest tests/test_L01_08.py -q -m "not slow"` | 0 | 8 passed, 1 deselected |
| `pytest tests/test_L01_08.py tests/test_L01_07.py tests/test_L01_06.py tests/test_L01_04.py -q -m "not slow"` | 0 | **36 passed**, 4 deselected (16.84 с) |
| `pytest tests/test_L01_08.py tests/test_L01_07.py tests/test_L01_06.py tests/test_L01_04.py -q -k "l0104_07 or l0106_07 or l0107_07 or l0108_07"` | 0 | **4 passed** (161.88 с; один прогон ноутбука через `l01_executed`) |
| `pytest tests/test_P1_06.py tests/test_ENV40.py tests/test_ENV26.py -q -m "not slow and not aggregator"` | 1 | 29 passed; единственный красный — `test_p106_practices_untouched` (preexisting: 6 файлов `practice-kit/cases/.../llm/blocks.json` изменены в базе `55ff5c79`, не нами) |
| `pytest tests/test_L01_01.py -q -k "block_section or cluster_section"` | 0 | 2 passed |
| `pytest tests/test_AI_core_untouched.py -q --basetemp=R:\b` | 0 | 17 passed |
| `pytest tests/test_V1.py -q -m "not slow and not aggregator" -k "not corpus_total"` | 0 | 27 passed, 4 deselected |
| `pytest tests/test_ENV06.py -q` | 0 | 13 passed |

## Давние красные / вне задачи

- `test_p106_practices_untouched` — preexisting расхождение `practice-kit/cases/p2..p7/.../llm/blocks.json`
  относительно BASE P1-06; L01-08 не затрагивает practice-kit.
- F7: 6×`test_L01_01`, `test_ENV01E` (чужой `.github/workflows/publish_versions.yml`), 2 счётчика `test_V1`
  (`189 != 192`, `200 != 203`) — не чинились.
- Синхронизация Teacher/student и проверка Lectoria (§12) не выполнялись — задача in progress.
