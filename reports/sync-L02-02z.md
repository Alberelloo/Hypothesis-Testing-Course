# L02-02z — синхронизация лекции 02 (L02-02 a–f): HTC → Teacher Version → студенческий AITH-2027

**Дата:** 2027-01-02 · **R4–R6 выполнены локально; push не выполнялся.** **Спека:** `specs/L02-02z.md` v1.4.
**Источник:** интегрированный `main` HTC (merge `494655f7`, docs/README `ec3627bf`, ff-only; финальный closing docs-коммит L02-02z). **Lectoria проверена на локальном инстансе; внешние не проверялись.**

## Таблица синхронизации

| repo / remote | worktree | ветка | commit | путь | sha256 | дата |
|---|---|---|---|---|---|---|
| HTC (`Alberelloo/Hypothesis-Testing-Course`) | `.course-tools/work/l02-02-integration` / main | `l02-02-integration` → `main` (ff-only) | merge `494655f7`, docs/README `ec3627bf` + closing L02-02z | `1. Дизайн и анализ экспериментов/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb` | `b27c81e877820182c2c0ece89b579e926113d87cf9be8eacd0673c0c10f38158` (1 992 437 байт) | 2027-01-02 |
| HTC | там же | main | те же | `.../README.md` | `25d43077408902251a8f90792779aba20a95f49f9e8b4705d69888e269a56201` (7496 байт) | 2027-01-02 |
| Teacher Version (`Alberelloo/Design_and_Analysis_of_Experiments-AITH-2027-Teacher-version`) | `.course-tools/work/l02-02-teacher` | `l02-02-sync` → `main` (ff-only) | `1a91228673ac0612b6c5d98d5d1c9091979da9c1` | `lectures/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb` | `b27c81e877820182c2c0ece89b579e926113d87cf9be8eacd0673c0c10f38158` | 2027-01-02 |
| Teacher Version | `.course-tools/work/l02-02-teacher` | main | `1a912286…` | `.../README.md` | `25d43077408902251a8f90792779aba20a95f49f9e8b4705d69888e269a56201` | 2027-01-02 |
| Студенческий AITH-2027 (`Alberelloo/Design_and_Analysis_of_Experiments-AITH-2027`) | `.course-tools/work/l02-02-student` | `l02-02-sync` → `main` (ff-only) | `74fe516ecd26b07f6ef36b2ce49d8a52cd15f0e3da016c015103b2ffd46e0f78` | `lectures/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb` | `b27c81e877820182c2c0ece89b579e926113d87cf9be8eacd0673c0c10f38158` | 2027-01-02 |
| Студенческий AITH-2027 | `.course-tools/work/l02-02-student` | main | `74fe516e…` | `.../README.md` | `25d43077408902251a8f90792779aba20a95f49f9e8b4705d69888e269a56201` | 2027-01-02 |

## R4–R6

- **R4 (Teacher):** worktree создан от актуального чистого main `6b89ded5a6adffe0e5f6babe41bf6c8b2e407b06` (ветка `l02-02-sync` не существовала; старые `l02-01-teacher`/`l02-01-sync` не тронуты). Скопированы только `lecture.ipynb` + `README.md` из интегрированного HTC main; sha обоих совпали с HTC; `git status --short` — только 2 M-файла; diff 2 files (60 insertions, 1125 deletions). Коммит `1a91228673ac0612b6c5d98d5d1c9091979da9c1` «L02-02z: синхронизация лекции 02 (L02-02 a–f)»; `git merge --ff-only l02-02-sync` в clean main клона → main `6b89ded5→1a912286`, status clean. Teacher-only материалы/практики не менялись.
- **R5 (студент):** worktree от чистого main `e8468e098a54e5f368f62c2d5d9824ac77743acea02e1debf664c9cc8456dd63` (старые `l02-01-student`/`l02-01-sync` не тронуты). Скопированы только те же 2 файла; sha совпали с HTC/Teacher; status — 2 M; diff 2 files (60 insertions, 1125 deletions). Коммит `74fe516ecd26b07f6ef36b2ce49d8a52cd15f0e3da016c015103b2ffd46e0f78`; ff-only main `e8468e09→74fe516e`, status clean. Студенческие практики/другие лекции/teacher-only не переносились и не менялись.
- **R6 (Lectoria):** после интеграции HTC main пересобран (`site/build_site.py` rc0, `env: lessons 24, slides 501`; env-check 24/24). Локальный сервер `http://127.0.0.1:8000` (PID 4796, существовавший процесс; не убивали, свой не запускали) отдаёт `GET /data/l02.json` — HTTP 200, **1 999 254 байта**, sha256 **`2fceb5ecd378798c8cc1e61db4a040ade59b8c80b797b842329c3b2ed94bc5e4`** = локальному `site_build/env/data/l02.json`; 119 cells/28 slides, 8 `toc:false`, frames нет. Headless/CDP Edge `http://127.0.0.1:8000/read.html#l02` (1258×802): DOM `.cell` **119**; **12** walkthrough-боксов в порядке `cell-19, cell-23, cell-40, cell-43, cell-57, cell-65, cell-74, cell-82, cell-85, cell-90, cell-94, cell-105` (cell-40 — label + `<ul>` 3 `<li>` без содержательного `<p>`-тела; cell-43 и cell-94 — label+1 `<p>`; остальные 10 — label+1 `<p>`); `details.code-block` **18**; `.katex-display` **34**; overflow ровно **`cell-32` 955/874 и `cell-47` 994/906**; таблиц **5**; `.cell-interactive`=1 (cell-42 c34, widget-view на месте); frames=0, ranges=0; TOC (#toc) **25** — после «Типы метрик» сразу «Матрица ошибок…», 8 скрытых пунктов отсутствуют; new43 «Чем больше эффект…» виден, [45] MDE-текст (без старого verdict), [46] PNG-only, [47] old PPG, [48] H3b, [49] ZM2, [91–94] проверка корректности/код/бокс на месте; b14-блок/идентификаторы, калькулятор/115 520/57 760/sample_size_calculator, «Конец первой пары», Futility/бесперспективность, старые MDE-выводы `0.16679780437430508`/`MDE ≈ 0.167` в HTML/DOM отсутствуют; refs-якоря и targets [17]/[32] целы; 0 kernel-URL, HTTP-ошибок кроме favicon нет. **`LECTORIA_CHECK: OK`** (локальный инстанс; внешние не проверялись/не менялись).

## Чистота и push

- HTC main: ff-only на `l02-02-integration`; `git status --porcelain` содержит только чужой незакоммиченный `specs/P3-01.md` (не наш; не коммитился/не менялся). Teacher main и student main: status clean.
- Push не выполнялся ни в одном репозитории; force/rebase не применялись. Старые worktree/ветки `l02-01-*` сохранены.

## Доработка v1.5 (test-only; синхронизация и Lectoria без изменений)

Integration обновлён merge `main` `b3874b4faa478182e86e253a1dfcf94fbe679418` (merge `8f5badea`); production/lecture/README/l02.json не менялись, поэтому Teacher `1a912286…`, student `74fe516e…`, sha lecture `b27c81e8…158` и README `25d43077…56201`, Lectoria HTTP sha `2fceb5ec…c5e4` и `LECTORIA_CHECK: OK` остаются в силе. Push не выполнялся; main HTC не ff-ился (остаётся `b3874b4f`), закрывающий ff/acceptance — за оркестратором.
