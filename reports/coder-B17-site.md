# Отчёт кодера · B17-site

Спека: `specs/B17-site.md`. Скилл: `lecture-authoring`. ADR: `docs/decisions/0015-b17-experiment-process.md` (дополнение к D1).

## Что изменено

| Файл | Суть |
|---|---|
| `site/build_site.py` | `Lesson.playbook` / `playbook_dir`; `build_playbook` пишет `course-N/<slug>-playbook/<f>` (источник + `make_link_rewriter`); `playbook_links` переписывает `](playbook/<f>.md[#якорь])` в markdown-ячейках страницы занятия через `page_link`, только для существующих файлов; nav-строки `"{id} · {H1}"` сразу после занятия, порядок `sorted()`; `main()` печатает ещё `playbook pages: N`; строка в docstring |
| `docs/decisions/0015-b17-experiment-process.md` | Абзац «Дополнение (B17-site, 2026-12-03)» к D1; фраза «Плейбук не попадает на сайт…» в «Последствиях» заменена ссылкой на дополнение |
| `docs/PROGRESS.md` | Запись B17-site (code), результат mkdocs-проверки, ограничение Colab, кандидат (см. ниже) |
| `IMPROVEMENT-BACKLOG.md` | У B17-site статус `code` |
| `specs/B17a.md`, `specs/B17-site.md` | Спеки архитектора, включены в коммит |

## Проверки

- `python3 site/build_site.py`: код 0, `lessons: 29`, `playbook pages: 2`.
- `diff -r` с эталонной сборкой до правки: отличаются только `docs/course-1/l17.ipynb` (3 ссылки `playbook/…` → `l17-playbook/…`), новая папка `docs/course-1/l17-playbook/` (2 файла) и две строки nav в `mkdocs.yml`.
- `.venv-tests/bin/pytest tests/ -q -m "not slow"`: 1559 passed, 2 skipped, 17 deselected.

## Проверка mkdocs (scratch venv, mkdocs 1.6.1, material 9.8.2, mkdocs-jupyter 0.27.0)

- `mkdocs build -f site_build/mkdocs.yml`: код 0; WARNING с `-playbook` нет (единственный WARNING — общее предупреждение о MkDocs 2.0).
- Существуют `course-1/l17-playbook/lifecycle-and-roles/index.html` и `…/design-doc-template/index.html`.
- **Ссылки между страницами-ноутбуками битые и до задачи.** В `course-1/l17/index.html` тело страницы содержит сырые `href="l04.ipynb"`, `href="p1.ipynb"` и т. д.; от URL `course-1/l17/` они ведут в несуществующий `course-1/l17/l04.ipynb` (mkdocs-jupyter не переписывает такие ссылки). Ссылки на плейбук сделаны по той же схеме (`page_link`), в HTML: `href="l17-playbook/lifecycle-and-roles.md"`, `href="l17-playbook/design-doc-template.md"` — от `course-1/l17/` резолвятся в `course-1/l17/l17-playbook/….md`, то есть тоже не откроются. Страницы плейбука в nav работают (`../l17-playbook/…/` в боковом меню страницы 17).
- На страницах плейбука (обычный md) mkdocs переписывает ссылки сам: `../l03.ipynb` → `../../l03/` (из `course-1/l17-playbook/<f>/` — `course-1/l03/`, верно).
- По спеке отдельной схемы для плейбука не делал; наблюдение записано в PROGRESS как кандидат (общая починка ссылок между ноутбуками).

## Отступления

1. В D1 ADR 0015 исправлено также устаревшее «на сайте и в Colab ссылка не откроется (плейбук на сайт не копируется)» — теперь «на сайте — см. дополнение; в Colab не откроется». Иначе ADR противоречил бы своему же дополнению. Спека явно называет только фразу в «Последствиях».

## Непокрытое

- `tests/test_B17site.py` и строка в `tests/README.md` — тестер.
- Статус B17-site в бэклоге — `code`; `done` ставит форман.
