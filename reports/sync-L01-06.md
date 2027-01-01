# L01-06 — синхронизация учебного содержания лекции 01 (R4–R6)

**Дата:** 2027-01-01 · **Спека:** `specs/L01-06.md` v1.0 · **Исполнитель:** кодер
**Область:** перенос принятого ноутбука лекции 01 (вторая итерация правок) в Teacher Version и
студенческий AITH-2027. Только `lecture.ipynb`, байт-в-байт из принятой ветки `l01-06-v2`
(HTC, HEAD `3e016a1c`). README и иные файлы не менялись.

## Реестр синхронизации

| repo / remote | worktree | ветка | commit | путь | sha256 | дата |
|---|---|---|---|---|---|---|
| Hypothesis-Testing-Course (источник; `Alberelloo/Hypothesis-Testing-Course`) | `.course-tools/work/l01-06-v2` | `l01-06-v2` | `3e016a1cd7ec6bfbbdadf90383ccae2b6e1c2cd6` | `1. Дизайн и анализ экспериментов/01. Статистика в Python. Бутстрап/lecture.ipynb` | `0C1895FD0D101B894A41DFFC638851C356E14F179102707B3A248972BEE4A079` | 2027-01-01 |
| Teacher Version (`Alberelloo/Design_and_Analysis_of_Experiments-AITH-2027-Teacher-version`) | `.course-tools/work/l01-06-teacher` | `l01-06-sync` | `860ca2831f71c6c2080c8e4941dd6b1f74ba9648` | `lectures/01. Статистика в Python. Бутстрап/lecture.ipynb` | `0C1895FD0D101B894A41DFFC638851C356E14F179102707B3A248972BEE4A079` | 2027-01-01 |
| Студенческий AITH-2027 (`Alberelloo/Design_and_Analysis_of_Experiments-AITH-2027`) | `.course-tools/work/l01-06-student` | `l01-06-sync` | `bdae8336ca91982953d9b5d1da1bb38b30cfc55a98d7623eaaabd95a041adf4f` | `lectures/01. Статистика в Python. Бутстрап/lecture.ipynb` | `0C1895FD0D101B894A41DFFC638851C356E14F179102707B3A248972BEE4A079` | 2027-01-01 |

## Проверки

- `Get-FileHash -Algorithm SHA256` до и после коммита в обоих целевых worktree: sha256 совпадает
  с источником (`0C1895FD…A079`).
- `git diff --stat` и `git diff --numstat HEAD~1 HEAD` в каждом целевом worktree: изменён ровно один
  файл — `lectures/01. Статистика в Python. Бутстрап/lecture.ipynb` (179 вставок, 217 удалений).
- После коммитов `git status --porcelain` в обоих worktree пуст.
- Сообщения коммитов начинаются с `L01-06:`; push и слияние не выполнялись.

## Lectoria

Lectoria будет пересобран из нового main после интеграции веток и проверен фактическим отображением
`read.html#l01` (70 ячеек, без `.frames-panel`/слайдера у l01, blue-box выводы, таблица с `<br>`/`•`,
формулы без горизонтального скролла). До интеграции и этой проверки задача остаётся in progress.
