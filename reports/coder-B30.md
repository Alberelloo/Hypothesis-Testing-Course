# Отчёт кодера: B30 (внутренние ссылки сайта)

## Что изменено
- `site/build_site.py`: `page_url`; `page_link` ветвится по типу источника (R1 для `.ipynb`: URL каталога, `./` для пустого relpath; R2 для md: файловая форма, как было); `playbook_links` и `make_link_rewriter` идут через `page_link`; `repo_file_links` (R3) применяется к md-ячейкам страницы занятия (после `pb_links(rewrite(...))`) и к страницам плейбука; docstring модуля.
- `.gitignore`: `.venv-site/`.
- `docs/decisions/0016-site-link-scheme.md` (новый); `docs/decisions/0015-…md`: фраза про B30/ADR 0016.
- `docs/PROGRESS.md`: строка B30 (code), кандидат «картинки `assets/` в 10 не публикуются»; `IMPROVEMENT-BACKLOG.md`: статус B30 = code.
- `specs/B30.md` в коммите. Исходники курса и тесты не тронуты.

## Обход HTML (скрипт в scratchpad, вне репо; `.venv-site` по `site/requirements.txt`: mkdocs 1.6.1, mkdocs-material 9.8.2, mkdocs-jupyter 0.27.0)
- BASE (до правки): `mkdocs build` код 0, 1444 внутренних `href`, **93 битых** (87 `*.ipynb`, 3 `*.md`, 3 `data/generate_data.py`). На `course-1/l17/` битые `l04.ipynb`, `l17-playbook/lifecycle-and-roles.md` и др.
- REV (после): `mkdocs build` код 0, строк `contains a link` — 0 (единственный WARNING — общий баннер MkDocs 2), 1441 `href`, **0 битых**; контрольные `../l04/` и `../l17-playbook/lifecycle-and-roles/` на `course-1/l17/` разрешаются.
- R3: ровно 3 ссылки (`data/generate_data.py` в 1.П2, 1.П4, 2.П2) -> `GITHUB_BLOB`. Ссылка на `docs/NUMBERING.md` в `course-1/index.md` была абсолютным GitHub blob URL и раньше.
- Ссылок типов вне R1–R3 не найдено.

## Тесты
`python3 site/build_site.py` код 0 (`lessons: 29`). `pytest tests/ -q -m "not slow"`: 2 failed, 1579 passed, 2 skipped. Падают только ожидаемые:
- `test_B17site.py::test_inv_2_relative_playbook_links_resolve[1.17]`
- `test_B17site.py::test_inv_2_links_cover_referenced_playbook_pages[1.17]`
(П1: ожидания правит тестер.)

## Не покрыто / замечания
- `tests/test_B30.py`, правка П1 и `tests/README.md` — за тестером. Slow-тесты не запускались.
- Картинки `assets/` в 10 не публикуются — записано в PROGRESS.
