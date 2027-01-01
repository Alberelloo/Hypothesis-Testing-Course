# L01-07 — синхронизация учебного содержания лекции 01 (R4–R6)

**Дата:** 2027-01-01 · **Спека:** `specs/L01-07.md` v1.0 · **Исполнитель:** кодер
**Область:** перенос принятого ноутбука лекции 01 (третья итерация правок) в Teacher Version и
студенческий AITH-2027. Только `lecture.ipynb`, байт-в-байт из принятой ветки `l01-07-v2`
(HTC, HEAD `6b395b13`). README и иные файлы не менялись.

## Реестр синхронизации

| repo / remote | worktree | ветка | commit | путь | sha256 | дата |
|---|---|---|---|---|---|---|
| Hypothesis-Testing-Course (источник; `Alberelloo/Hypothesis-Testing-Course`) | `.course-tools/work/l01-07-v2` | `l01-07-v2` | `6b395b134ce6be57e4650760b2fcb6e6e92fc361` | `1. Дизайн и анализ экспериментов/01. Статистика в Python. Бутстрап/lecture.ipynb` | `B6DE072A67E717EAB9A3E455A5230E3A3E3D47E6CCC73133A58CC45450E7DEEC` | 2027-01-01 |
| Teacher Version (`Alberelloo/Design_and_Analysis_of_Experiments-AITH-2027-Teacher-version`) | `.course-tools/work/l01-07-teacher` | `l01-07-sync` | `73b0572876f2e953d0866d613405c1de52680956` | `lectures/01. Статистика в Python. Бутстрап/lecture.ipynb` | `B6DE072A67E717EAB9A3E455A5230E3A3E3D47E6CCC73133A58CC45450E7DEEC` | 2027-01-01 |
| Студенческий AITH-2027 (`Alberelloo/Design_and_Analysis_of_Experiments-AITH-2027`) | `.course-tools/work/l01-07-student` | `l01-07-sync` | `6a687174d2d7a91e97447eee7ef1cec9bce5db2bbaf87f58e91d113dcb9f8ad0` | `lectures/01. Статистика в Python. Бутстрап/lecture.ipynb` | `B6DE072A67E717EAB9A3E455A5230E3A3E3D47E6CCC73133A58CC45450E7DEEC` | 2027-01-01 |

## Проверки

- `Get-FileHash -Algorithm SHA256` до и после коммита в обоих целевых worktree: sha256 совпадает
  с источником (`B6DE072A…EEC`).
- `git diff --stat` и `git diff --numstat HEAD~1 HEAD` в каждом целевом worktree: изменён ровно один
  файл — `lectures/01. Статистика в Python. Бутстрап/lecture.ipynb` (50 вставок, 58 удалений).
- После коммитов `git status --porcelain` в обоих worktree пуст.
- Сообщения коммитов начинаются с `L01-07:`; push и слияние не выполнялись.

## Lectoria

Lectoria будет пересобран из нового main после интеграции веток и проверен фактическим отображением
`read.html#l01`: 70 ячеек, 10 walkthrough-боксов (у [16] — один бокс с тремя абзацами внутри),
[20]/[22] без боксов, таблица с `• `/`<br>`, без «Как читать графики»/удалённых абзацев, формулы без
горизонтального скролла; у l06 панелей кадров 0. До интеграции и этой проверки задача остаётся in progress.
