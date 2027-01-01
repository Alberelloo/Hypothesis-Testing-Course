# L01-04 — синхронизация учебного содержания лекции 01 (R4–R6)

**Дата:** 2027-01-01 · **Спека:** `specs/L01-04.md` v1.3 · **Исполнитель:** кодер
**Область:** перенос принятого ноутбука лекции 01 в Teacher Version и студенческий AITH-2027.
README и иные файлы не менялись; `lecture.ipynb` скопирован байт-в-байт из принятой ветки
`l01-04-v2` (HTC, HEAD `78664778`).

## Реестр синхронизации

| repo / remote | worktree | ветка | commit | путь | sha256 | дата |
|---|---|---|---|---|---|---|
| Hypothesis-Testing-Course (источник; `Alberelloo/Hypothesis-Testing-Course`) | `.course-tools/work/l01-04-v2` | `l01-04-v2` | `78664778c358314977a46d2e715bbb97e2169fba` | `1. Дизайн и анализ экспериментов/01. Статистика в Python. Бутстрап/lecture.ipynb` | `836E7C7E3D12B49D9ED866ED4A1C6E7940F7E2CFCD8DFEE758ED511C7FC50631` | 2027-01-01 |
| Teacher Version (`Alberelloo/Design_and_Analysis_of_Experiments-AITH-2027-Teacher-version`) | `.course-tools/work/l01-04-teacher` | `l01-04-sync` | `5e1f9118acdf43f2b2499f4a772c332a1d537dcc` | `lectures/01. Статистика в Python. Бутстрап/lecture.ipynb` | `836E7C7E3D12B49D9ED866ED4A1C6E7940F7E2CFCD8DFEE758ED511C7FC50631` | 2027-01-01 |
| Студенческий AITH-2027 (`Alberelloo/Design_and_Analysis_of_Experiments-AITH-2027`) | `.course-tools/work/l01-04-student` | `l01-04-sync` | `71ad957327d04e2db071275353a03495ffd36a844eaf11569aaa7182b128b29a` | `lectures/01. Статистика в Python. Бутстрап/lecture.ipynb` | `836E7C7E3D12B49D9ED866ED4A1C6E7940F7E2CFCD8DFEE758ED511C7FC50631` | 2027-01-01 |

## Проверки

- `Get-FileHash -Algorithm SHA256` в обоих целевых worktree до и после коммита: sha256 совпадает
  с источником (`836E7C7E…0631`).
- `git diff --stat` / `git diff --numstat HEAD~1 HEAD` в каждом целевом worktree: изменён ровно один
  файл — `lectures/01. Статистика в Python. Бутстрап/lecture.ipynb` (788 вставок, 225 удалений).
- После коммитов `git status --porcelain` в обоих worktree пуст.
- Сообщения коммитов начинаются с `L01-04:`; push и слияние не выполнялись.

## Lectoria

На момент синхронизации Lectoria-сервер `127.0.0.1:8000` пока отдаёт старый `main`
(`site_build/env`: 72 ячейки в l01, `frames=0`) — это состояние до интеграции. После интеграции
веток в main Lectoria будет пересобран из нового бандла и проверен фактическим отображением
(текст, порядок, выводы, слайдер кадров); до этого задача остаётся in progress.
