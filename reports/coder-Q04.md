# coder-Q04

Спека `specs/Q04.md`. Семь текстовых правок R1–R7, BASE = HEAD `5f5f119` (Q13 и B22 уже в ветке).

## Что изменено
- `bank/04-p4-sequential.md` — R1 (убрано «эффект постоянен во времени»), R2 (источники C и D → разделы 09 «Сравнение подходов», «Что отчитывать после остановки»).
- `bank/03-p2-power.md` — R3 (вопрос 1: «MDE выбран равным MEI», иначе границей служит MEI).
- `bank/06-p7-decision.md`, `bank/index.md` — R4 (`03` → `02` в перечне занятий П7).
- `17. AB тесты в компаниях/playbook/gray-result-protocol.md` — R5 (абзац под таблицей «Три случая»: TOST на уровне α ≡ интервал 1−2α; обычный 1−α строже; URL на 02 прежний).
- `17. AB тесты в компаниях/lecture.ipynb` — R6 (`b17b-srm`), R7 (`b17b-gray`): только две строки `source`. Round-trip `json.dumps(indent=1, ensure_ascii=False) + "\n"` до правки совпадал с файлом побайтно; `git diff` по ноутбуку — 2 строки.
- `docs/PROGRESS.md` (строка Q04, статус code; семь кандидатов зачёркнуты «закрыто Q04»), `IMPROVEMENT-BACKLOG.md` (Статус карточки Q04).

## «Аддитивность» (INV-2)
В 17 это заголовок `### Аддитивность` (строка с `#`), ссылка банка проходит правило INV-2; правка не потребовалась. Моей проверкой по всему банку (правило INV-2, `занятие|семинар NN, «…»`, строки `#`/`**` markdown-ячеек, в том числе ноутбуки с `source` строкой, как 07) — 0 непройденных ссылок.

## Проверки
- `python3 site/build_site.py` — rc 0 (lessons 29, playbook 5, bank 7).
- `pytest -m "not slow"` по test_B12bank, B17a, B17b, B16, B17c, B17site, Q13: 289 passed, 7 failed. Падения не связаны с Q04:
  - `test_B07c::test_inv_1_head_prefix…` («источник ячейки 56 изменён»: `isf(0.0005)` → `isf(0.001)`) — следствие B22 (cell-056); тем же объясняются вложенные `test_B17a/B17b::test_inv_3_b07c_green_on_head`, `test_B17b::test_inv_5[...]`, `test_B12bank::test_inv_6_nested…`. Вопрос к тестеру/ревьюеру B22: обновить ожидание B07c.
  - Падения `test_B17site`, `test_B30`, `test_B01::site_pages_count` (15 != 22) в том прогоне — гонка за `site_build/` с параллельными сборками; после повторной сборки `test_B17site` (без `inv_5`) — 36 passed.
- Лог: scratchpad `q04/pytest.log`.

## Не покрыто
- `tests/test_Q04.py` и строка в `tests/README.md` — зона тестера.
