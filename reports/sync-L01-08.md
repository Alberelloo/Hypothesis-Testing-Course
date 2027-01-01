# L01-08 — синхронизация учебного содержания лекции 01 (R4–R6)

**Дата:** 2027-01-01 · **Спека:** `specs/L01-08.md` v1.0 · **Исполнитель:** кодер
**Область:** перенос принятого ноутбука лекции 01 (четвёртая итерация правок) в Teacher Version и
студенческий AITH-2027. Только `lecture.ipynb`, байт-в-байт из принятой ветки `l01-08-v2`
(HTC, HEAD `75db48ef`). README и иные файлы не менялись.

## Реестр синхронизации

| repo / remote | worktree | ветка | commit | путь | sha256 | дата |
|---|---|---|---|---|---|---|
| Hypothesis-Testing-Course (источник; `Alberelloo/Hypothesis-Testing-Course`) | `.course-tools/work/l01-08-v2` | `l01-08-v2` | `75db48ef8e8ac7ccf88b198b727780f3b11e6c92` | `1. Дизайн и анализ экспериментов/01. Статистика в Python. Бутстрап/lecture.ipynb` | `A8BC4687FBCDA0A6794AB07993359918EACE50BF1EF25809FC0054B3766E56C0` | 2027-01-01 |
| Teacher Version (`Alberelloo/Design_and_Analysis_of_Experiments-AITH-2027-Teacher-version`) | `.course-tools/work/l01-08-teacher` | `l01-08-sync` | `797022dff9d536cddeb2cd0befbd2cadc69e3082` | `lectures/01. Статистика в Python. Бутстрап/lecture.ipynb` | `A8BC4687FBCDA0A6794AB07993359918EACE50BF1EF25809FC0054B3766E56C0` | 2027-01-01 |
| Студенческий AITH-2027 (`Alberelloo/Design_and_Analysis_of_Experiments-AITH-2027`) | `.course-tools/work/l01-08-student` | `l01-08-sync` | `8ac74b2d0193e8c05ff7a6919d7f327a43f9330423df7aa80b58ea4b80ab3048` | `lectures/01. Статистика в Python. Бутстрап/lecture.ipynb` | `A8BC4687FBCDA0A6794AB07993359918EACE50BF1EF25809FC0054B3766E56C0` | 2027-01-01 |

## Проверки

- `Get-FileHash -Algorithm SHA256` до и после коммита в обоих целевых worktree: sha256 совпадает
  с источником (`A8BC4687…56C0`).
- `git diff --stat` и `git diff --numstat HEAD~1 HEAD` в каждом целевом worktree: изменён ровно один
  файл — `lectures/01. Статистика в Python. Бутстрап/lecture.ipynb` (110 вставок, 77 удалений).
- После коммитов `git status --porcelain` в обоих worktree пуст.
- Сообщения коммитов начинаются с `L01-08:`; push и слияние не выполнялись.

## Lectoria

Lectoria будет пересобран из нового main после интеграции веток и проверен фактическим отображением
`read.html#l01`: 72 ячейки; code-блоки [54], [56], [58] присутствуют в DOM (`<details class="code-block">`,
при раскрытии видны `bootstrap_effect`, `default_rng(42)`/`R = 1000`/`fp_p` и
`default_rng(43)`/`R_pow = 1000`/`reject_p`); 10 walkthrough-боксов (у [16] 3 абзаца внутри одного бокса);
[20]/[22] без бокса; списки/вложенность [53], заголовок и bullets [55]; таблица в [59] — 9 `<tr>`, 24 `<td>`
(16 содержательных `• ` с `<br>`); у l06 панелей кадров 0. До интеграции и этой проверки задача in progress.
