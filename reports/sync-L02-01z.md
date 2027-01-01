# L02-01z — синхронизация лекции 02 (STYLE-01): HTC → Teacher Version → студенческий AITH-2027

**Дата:** 2027-01-02 · **R4–R6:** выполнены (локально; push не выполнялся) · **Спека:** `specs/L02-01z.md` v1.1.
**Источник:** интегрированный `main` HTC (merge `1d6efbc8`, docs `ee816fb0`, закрывающий docs-коммит L02-01z; main ff-only).
**Push не было ни в одном репозитории; Lectoria проверена на локальном инстансе; внешние инстансы не проверялись.**

## Реестр синхронизации

| repo / remote | worktree | ветка | commit | путь | sha256 | дата |
|---|---|---|---|---|---|---|
| Hypothesis-Testing-Course (HTC, `Alberelloo/Hypothesis-Testing-Course`) | `.course-tools/work/l02-01-integration` / main | `l02-01-integration` → `main` (ff-only) | `1d6efbc8` (merge), `ee816fb0` (docs) + закрывающий docs-коммит `L02-01z:` | `1. Дизайн и анализ экспериментов/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb` | `076E8771C8FCA518BD659E4F9D1D95E69FFB60051C249D2F60D6C9C76932F08D` | 2027-01-02 |
| Teacher Version (`Alberelloo/Design_and_Analysis_of_Experiments-AITH-2027-Teacher-version`) | `.course-tools/work/l02-01-teacher` | `l02-01-sync` → `main` (ff-only) | `6b89ded5a6adffe0e5f6babe41bf6c8b2e407b06` | `lectures/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb` | `076E8771C8FCA518BD659E4F9D1D95E69FFB60051C249D2F60D6C9C76932F08D` | 2027-01-02 |
| Студенческий AITH-2027 (`Alberelloo/Design_and_Analysis_of_Experiments-AITH-2027`) | `.course-tools/work/l02-01-student` | `l02-01-sync` → `main` (ff-only) | `e8468e098a54e5f368f62c2d5d9824ac77743acea02e1debf664c9cc8456dd63` | `lectures/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb` | `076E8771C8FCA518BD659E4F9D1D95E69FFB60051C249D2F60D6C9C76932F08D` | 2027-01-02 |

## R4–R6

- **R4 (Teacher):** worktree создан от актуального main `ee530a6bf8fe9141c2164e93182cf4d7a230fbdb` (чистый); скопирован только `lecture.ipynb` из интегрированного HTC main; sha256 до/после = `076E8771…F08D`; `git diff --stat HEAD~1 HEAD` — один файл (344 вставки, 797 удалений); коммит `6b89ded5…`; `git merge --ff-only l02-01-sync` из чистого main worktree → `main = 6b89ded5…`; status clean.
- **R5 (студент):** worktree создан от актуального main `e5b40db4f97f0d0755205c48a43d751b980c412a80df62b89597430f975228e4` (чистый); скопирован только тот же файл; sha256 = `076E8771…F08D`; diff — один файл (344 вставки, 797 удалений); коммит `e8468e09…`; `git merge --ff-only l02-01-sync` → `main = e8468e09…`; status clean. Teacher-only материалы и студенческие практики не переносились/не менялись.
- **R6 (Lectoria):** после интеграции HTC main пересобран `site_build/env/data/l02.json`: 2 019 486 байт, sha256 `9b19e4ea88c62faa73c4db0be2b9dc3cb1f0908acb1815f62eb8745e5d14d96a`; HTTP `http://127.0.0.1:8000/data/l02.json` (200, локальный процесс PID 4796, чужой процесс не убивали) — тот же размер/sha256; в JSON 128 cells, 30 slides, frames нет; [103]/[114] — боксы; [108] `l02-peeking-pvalue` и [112] `c100` outputs не пусты. Headless CDP/Edge (свежий профиль, viewport 1258×802) на `http://127.0.0.1:8000/read.html#l02`: 125 `.cell` (норма; в JSON 128), **14** walkthrough-боксов в порядке `cell-19, cell-23, cell-40, cell-44, cell-49, cell-59, cell-67, cell-77, cell-85, cell-88, cell-93, cell-99, cell-103, cell-114`, label «Что показывает вывод» и ровно label+1 `<p>` у каждого; 21 `details.code-block`, 35 `.katex-display`, overflow ровно `cell-32`, 5 таблиц, 2 `.cell-interactive` ([42],[48]), frames=0, ranges=0; `[98]` `details.code-block` (collapse) раскрывается и содержит `def plot_effects`; `[111]` `<img src="notebooks/l02/assets/l02_peeking.gif" alt="Анимация: в A/A-тестах доля ложных прокрасов растёт с каждым днём подглядывания" width="100%">`; `[123]`/`[126]` `<details>` присутствуют; [108]/[112] изображения на месте; финальные тексты видны, старые удалённые фразы отсутствуют; 0 kernel-URL/ошибок (favicon 404 допустим). **`LECTORIA_CHECK: OK`.**

## Проверки и чистота

- HTC main: `git status --porcelain` пуст; main fast-forward `a67de6f4 → l02-01-integration` (без merge-коммита сверху, без force); `1d6efbc8` merge-коммит, `ee816fb0` docs-коммит, закрывающий docs-коммит `L02-01z:` добавлен поверх и ff в main.
- Teacher main: `git status --porcelain` пуст, `git log -1 main` = `6b89ded5…`, файл sha256 = `076E8771…F08D`.
- Student main: `git status --porcelain` пуст, `git log -1 main` = `e8468e09…`, файл sha256 = `076E8771…F08D`.
- В Teacher/student изменён ровно один файл `lecture.ipynb`; teacher-only/student-лишние материалы не переносились.
- `git diff --name-status` в Teacher/student: только `M lectures/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb`.
- Lectoria — локальный инстанс; внешние инстансы не проверялись; push не выполнялся ни в одном репозитории.
