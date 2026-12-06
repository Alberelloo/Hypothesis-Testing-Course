# coder-B18

Изменено:
- П3 `practice.ipynb`: вставки `b18-did` (между `cell-019` и `cell-020`) и `b18-synth` (между `cell-073` и `cell-074`), тексты программно из fenced-блоков спеки; правка последней строки `cell-000`. Сериализация `json.dumps(indent=1, ensure_ascii=False)+"\n"` воспроизводила исходный файл побайтно до правки. Диф: +45 / −1 (строка `cell-000`), outputs не тронуты.
- `docs/decisions/0021-b18-did-synth-scaffold.md` (D1–D4), `docs/PROGRESS.md` (строка B18, кандидат «лекция 2.09» в П1 Курса II), `IMPROVEMENT-BACKLOG.md` (статус B18), `specs/B18.md` (добавлена в коммит).

Прогоны: не-slow тесты meta_structure, B01, B03, B04, B15a, B15c: 659 passed, 2 skipped; тесты, касающиеся П3 (B02, B08, B10a, B12bank, B13design, B17a/b/c, B29): 659 passed; `site/build_site.py` rc=0.

Не сделано (по границам спеки, роль тестера): `tests/test_B18.py`, строка в `tests/README.md`.
Спека покрыта полностью; неясностей нет.
