# L01-09 — синхронизация учебного содержания лекции 01 (R4–R6)

**Дата:** 2027-01-01 · **Спека:** `specs/L01-09.md` v1.0 · **Исполнитель:** кодер
**Область:** перенос принятого ноутбука лекции 01 (точечное удаление двух фраз про истинную разность
в A/B-блоке) в Teacher Version и студенческий AITH-2027. Только `lecture.ipynb`, байт-в-байт из
принятой ветки `l01-09-v2` (HTC, HEAD `69218f78`). README и иные файлы не менялись.

## Реестр синхронизации

| repo / remote | worktree | ветка | commit | путь | sha256 | дата |
|---|---|---|---|---|---|---|
| Hypothesis-Testing-Course (источник; `Alberelloo/Hypothesis-Testing-Course`) | `.course-tools/work/l01-09-v2` | `l01-09-v2` | `69218f7871adb9639e96b9165527d5f50e58ff03` | `1. Дизайн и анализ экспериментов/01. Статистика в Python. Бутстрап/lecture.ipynb` | `DB00B70F400AD79D56949464AA6027BA05AC23D06B20B7AB10F362009B2A4085` | 2027-01-01 |
| Teacher Version (`Alberelloo/Design_and_Analysis_of_Experiments-AITH-2027-Teacher-version`) | `.course-tools/work/l01-09-teacher` | `l01-09-sync` | `19c443b9b5ba3f5bfdb56732af46d64fd367e9d3` | `lectures/01. Статистика в Python. Бутстрап/lecture.ipynb` | `DB00B70F400AD79D56949464AA6027BA05AC23D06B20B7AB10F362009B2A4085` | 2027-01-01 |
| Студенческий AITH-2027 (`Alberelloo/Design_and_Analysis_of_Experiments-AITH-2027`) | `.course-tools/work/l01-09-student` | `l01-09-sync` | `8aa87646aa1a91958fc42acc0fadee62a659a4ceeed9409936c26190a6aa1452` | `lectures/01. Статистика в Python. Бутстрап/lecture.ipynb` | `DB00B70F400AD79D56949464AA6027BA05AC23D06B20B7AB10F362009B2A4085` | 2027-01-01 |

## Проверки

- `Get-FileHash -Algorithm SHA256` до и после коммита в обоих целевых worktree: sha256 совпадает
  с источником (`DB00B70F…4085`).
- `git diff --stat` и `git diff --numstat HEAD~1 HEAD` в каждом целевом worktree: изменён ровно один
  файл — `lectures/01. Статистика в Python. Бутстрап/lecture.ipynb` (1 вставка, 2 удаления).
- После коммитов `git status --porcelain` в обоих worktree пуст.
- Сообщения коммитов начинаются с `L01-09:`; push и слияние не выполнялись.

## Lectoria

Lectoria будет пересобран из нового main после интеграции веток и проверен фактическим отображением
`read.html#l01`: в [53] генератор — `ul` из 2 `li` (первый и второй bullet, без третьего про истинные
медианы/разность); [55] — box-абзац заканчивается `…p-value по бутстрепу со сдвигом к $H_0$ равно 0.0002.` без
предложения «Истинная разность, известная из генератора…»; в body нет удалённых фраз;
10 walkthrough-боксов, таблица 9 `<tr>`/24 `<td>`/16 содержательных, код-блоки [54]/[56]/[58] видны,
13 `.katex-display` без overflow, у l06 панелей 0. До интеграции и этой проверки задача in progress.
