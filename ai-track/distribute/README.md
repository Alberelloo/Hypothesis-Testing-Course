# Раздача, снимок и батч грейдера (AI-14)

Скрипты преподавателя для транспорта сдачи T1 (ADR 0033 D3): шаблон → репозиторий студента → снимок → батч грейдера.
Только stdlib; запуск из корня репозитория курса: `python ai-track/distribute/<скрипт>.py …`.
Всё, что пишут скрипты (`store/`, `snapshots/`, `archives/`, отчёты), лежит **вне** репозитория курса:
`--out`/`--store` внутри него → код 2, файлы не создаются. Ключи, логины и токены в репозиторий не кладутся.
Git: проверено на 2.43; нужны `git init -b`, `git bundle`, `git merge-base --is-ancestor`, `git archive`
(минимальную версию не проверяли [Гипотеза: ≥ 2.28 из-за `init -b`]).

Правило сдачи (DL-29): **сдача — последнее состояние ветки `main` в момент запуска снимка.** Тегов нет.
В материалах студента: «дедлайн = момент снимка».

## Процесс

1. `publish.py --out BARE` — публикует `ai-track/template/**` (+ `EXTRA_TEMPLATE_FILES`; `ROOT_TEMPLATE_FILES` — `WORKFLOW.md` из `ai-track/student/` в корень шаблона) в bare-репозиторий шаблона.
   Повторный запуск добавляет коммит поверх прежних; без изменений коммита нет.
2. `distribute.py --roster roster.csv --case ai-track/cases/<кейс> --variants <каталог вариантов> --template BARE
   --transport {manual,github} --store DIR [--accounts accounts.csv] [--org ORG]` — на каждую строку ростера
   (`repo_id,variant_id,group_id,transport`) клон шаблона с историей, коммит раздачи (`task.json` из шаблона кейса
   и `data/…` строго из `manifest.json` варианта) и `create`. Файлы панели `case.toml` не копируются; режим `local`
   дописывает в `.gitignore` строки из `case.toml`. В `store/` остаются `bases/`, `assignments.csv`, `variants/`.
   Каталог варианта: `<variants>/<variant_id>/{manifest.json, файлы из manifest без префикса data/}`.
3. Студент работает, коммитит в `main` (инструкция — AI-32).
4. `snapshot.py --roster … --task-id ID --deadline YYYY-MM-DD --store DIR [--inbox DIR] --out DIR` после дедлайна:
   `snapshots/<task_id>/<deadline>.csv` (`repo_id,sha,transport,archive_sha256,status`; статус `ok`, `missing` или
   `invalid`), журнал `<deadline>.log` с временем запуска и SHA, архивы в `archives/<task_id>/<deadline>/`.
   Сдача — не потомок коммита раздачи → `invalid`. Архив (bundle) хранится у преподавателя: последующий force-push
   снимок не меняет.
5. `batch_grade.py --snapshot CSV --store DIR --archives DIR --keys DIR --out DIR` — для строк `ok`: сверка sha256
   архива, выгрузка дерева SHA, `python -m grader`, отчёты в `<out>/<repo_id>/`. Ключ варианта — `<keys>/<variant_id>.json`.
   В stdout — по строке `<repo_id>: <статус>`; проблемы — в `<out>/batch.log`, код 1.

## Ручной путь

Транспорт `manual` не требует GitHub и сети. Студенту уходит `store/outgoing/<repo_id>.bundle`
(`git clone <repo_id>.bundle`). Сдача приходит файлом в `inbox/`: `<repo_id>.bundle`
(`git bundle create <repo_id>.bundle main`) или `<repo_id>.zip` (для студента без git). Оба файла сразу — `invalid`.
Zip кладётся поверх коммита раздачи; коммит создаётся с фиксированными автором `submission` и датой
`<deadline>T23:59:59+00:00`, поэтому один zip даёт один SHA. Записи с `..`, абсолютные пути, симлинки и каталог
`.git/` в zip — `invalid`; `.gitignore` шаблона действует (аудио не попадает). Для github — те же скрипты:
репозитории `<task_id>-<repo_id>` в организации, логины студентов только из приватного `accounts.csv`.

## Честные ограничения

- Снимок фиксирует состояние на момент запуска, а не на дедлайн: git не даёт доверенного времени push, поэтому
  дедлайн = момент запуска снимка, а не дата коммита (дата коммита подделывается). Что пришло позже снимка — не сдано.
- SHA доказывает целостность сдачи, но не время её создания.
- Для zip-сдачи дата коммита в SHA — условная (`<deadline>T23:59:59`), настоящего времени создания она не несёт.
- Размер распаковываемого zip не ограничивается; присылать архивы нужно из доверенного канала.
- Запросы к API GitHub в коде не проверены на живой организации [Гипотеза]: версия API и права токена сверяются
  с документацией GitHub при первом живом прогоне (пункт 5 чек-листа).

## Чек-лист заказчику (внешняя зависимость)

До закрытия чек-листа работает только `manual`.

1. Создать организацию GitHub курса; включить приватные репозитории; проверить квоту Actions для приватных
   репозиториев (smoke шаблона идёт в Actions).
2. Выпустить fine-grained токен преподавателя на организацию: Administration (write), Contents (write),
   доступ коллабораторов — по документации GitHub на дату выпуска; положить в `HYP_GITHUB_TOKEN` только на машине
   преподавателя. Без переменной скрипты github завершаются с `ExternalDependencyError`.
3. Настроить git-аутентификацию преподавателя (credential helper); токен в URL не подставляется.
4. Собрать `accounts.csv` (`repo_id,login`) в `local/`, вне git (персональные данные).
5. Пробный прогон на одном тестовом репозитории: publish → distribute → snapshot → batch_grade; сверить запросы
   API с документацией.
6. В настройках организации запретить force-push в `main` (DL-29): снимок хранит архив, но запрет убирает спор.
