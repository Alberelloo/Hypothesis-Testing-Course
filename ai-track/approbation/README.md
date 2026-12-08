# Пакет апробации AI-трека

Для заказчика и преподавателя. Всё, что агенты не могут закрыть сами (платёж, аккаунт, юридическая оценка, живые
студенты, отдельная машина), собрано в [customer-checklist.md](customer-checklist.md). Статус апробации —
«внешняя проверка после финализации»: курс работает на ручных путях и без неё. Решения (DL, OQ), ADR и реестр PPA
лежат в ветке feat/ai-redesign.

## Порядок

1. Заказчик закрывает пункты [customer-checklist.md](customer-checklist.md) со сроком «до апробации».
2. Преподаватель проводит апробацию по инструкциям и заполняет формы замеров.
3. Владелец PPA принимает решение о смене значения по AI-21 (строка «История» в реестре и одна строка в
   `ai-track/config/pre_pilot.toml`). Объём данных мал: решение опирается на сырые значения и разброс, не на «доказано».

## Инструкции

| Файл | Что проводится |
|---|---|
| [p2.md](p2.md) | разминка P2 на семи семинарах |
| [p1-p3.md](p1-p3.md) | P1 на П3 |
| [p1-p4.md](p1-p4.md) | P1 на П4 |
| [p1-p5.md](p1-p5.md) | P1 на П5 |
| [p4.md](p4.md) | защиты P4 по сдаче П5 |

## Формы замеров

Одна форма на каждый PPA, который проверит пилот: первая строка — маркер из `ai-track/config/pre_pilot.toml`,
вторая — заголовок CSV, данных в шаблоне нет. Идентификаторы — `repo_id`, `work_id`; имён студентов в формах нет.
Допущения с пометкой «не проверяется пилотом» (PPA-04, PPA-07, PPA-18) форм не имеют.

| PPA | Форма | Что замеряется |
|---|---|---|
| PPA-01 | [forms/ppa-01.csv](forms/ppa-01.csv) | калибровка P4 (EXT-14) |
| PPA-02 | [forms/ppa-02.csv](forms/ppa-02.csv) | число работ для калибровки |
| PPA-03 | [forms/ppa-03.csv](forms/ppa-03.csv) | ключевой критерий |
| PPA-05 | [forms/ppa-05.csv](forms/ppa-05.csv) | апелляции |
| PPA-06 | [forms/ppa-06.csv](forms/ppa-06.csv) | срок до разметки |
| PPA-08 | [forms/ppa-08.csv](forms/ppa-08.csv) | поздние апелляции |
| PPA-09 | [forms/ppa-09.csv](forms/ppa-09.csv) | ложные отказы на верных сдачах |
| PPA-10 | [forms/ppa-10.csv](forms/ppa-10.csv) | ложные отказы и пропуски |
| PPA-11 | [forms/ppa-11.csv](forms/ppa-11.csv) | время прогона и timeout |
| PPA-12 | [forms/ppa-12.csv](forms/ppa-12.csv) | время разминки P2 |
| PPA-13 | [forms/ppa-13.csv](forms/ppa-13.csv) | этапы пары |
| PPA-14 | [forms/ppa-14.csv](forms/ppa-14.csv) | перерасход времени |
| PPA-15 | [forms/ppa-15.csv](forms/ppa-15.csv) | токены модели |
| PPA-16 | [forms/ppa-16.csv](forms/ppa-16.csv) | WER и термины |
| PPA-17 | [forms/ppa-17.csv](forms/ppa-17.csv) | слоты защит |
| PPA-19 | [forms/ppa-19.csv](forms/ppa-19.csv) | работа агента у групп |
| PPA-20 | [forms/ppa-20.csv](forms/ppa-20.csv) | нагрузка преподавателя |
| PPA-21 | [forms/ppa-21.csv](forms/ppa-21.csv) | пороги выбора модели транскрипции |
| PPA-22 | [forms/ppa-22.csv](forms/ppa-22.csv) | апелляции P4 |
| PPA-23 | [forms/ppa-23.csv](forms/ppa-23.csv) | длина сводок аналитика |

## Источники

Перечень внешних зависимостей собран поиском по спекам, отчётам и документам трека:

```
grep -rn -e "внешн" -e "чек-лист" -e "AI-36" specs/ reports/ ai-track/ --include=*.md
grep -rln "AI-36" specs/ ai-track/ --include=*.md --include=*.py
```

Каждый файл, где есть ссылка на этот пакет, сопоставлен с `EXT-ID`; новый файл со ссылкой без строки здесь не пройдёт
тест пакета.

| Файл | EXT-ID |
|---|---|
| `specs/AI-12.md` | EXT-13 |
| `specs/AI-14.md` | EXT-01, EXT-16, EXT-18 |
| `specs/AI-15.md` | EXT-13 |
| `specs/AI-17.md` | EXT-07, EXT-08 |
| `specs/AI-18.md` | EXT-06 |
| `specs/AI-24c.md` | EXT-04 |
| `specs/AI-27.md` | EXT-04 |
| `specs/AI-28.md` | EXT-02, EXT-03, EXT-05 |
| `specs/AI-32.md` | EXT-01 |
| `specs/AI-35.md` | EXT-09 |
| `specs/AI-37.md` | EXT-08 |
| `specs/AI-38.md` | EXT-07, EXT-08 |
| `specs/AI-41.md` | EXT-13 |
| `ai-track/p4/README.md` | EXT-06, EXT-07, EXT-08, EXT-12, EXT-17 |
| `ai-track/p4/consent.md` | EXT-09 |
| `ai-track/p4/retention.md` | EXT-09 |
| `ai-track/p4/CALIBRATION.md` | EXT-14 |
| `ai-track/p4/interfaces.py` | EXT-06, EXT-07 |
| `ai-track/p4/asr-protocol.md` | EXT-08 |
| `ai-track/variants/p3/README.md` | EXT-04 |
| `ai-track/cases/p3-group/teacher.md` | EXT-02, EXT-03, EXT-05 |
| `ai-track/distribute/README.md` | EXT-01, EXT-16, EXT-18 |
| `ai-track/grader/README.md` | EXT-10 |
