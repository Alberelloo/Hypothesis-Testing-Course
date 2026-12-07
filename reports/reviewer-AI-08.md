# Ревью AI-08

## Вердикт
FAIL

## Почему
Тесты зелёные, критерии 1-7 спеки выполнены буквально, окружение строится с нуля, таймаут на прогон из конфига, ссылки в `src/` отклоняются,
`nondeterministic` без чисел. Но найден обход на чистом Python, не названный пределом: жёсткая ссылка на ключ внутри `work`
(`os.link(KEY, "k.json")`) даёт прочесть ключ через `open("k.json")`, потому что хук проверяет путь, а не файл, а событие `os.link`
не перехватывается. Кроме того, `os.truncate`, `os.chmod`, `os.symlink`, `os.utime` и т. п. изменяют файлы вне `work` (мной обнулён ключ
фикстуры, восстановлен из git). Цель песочницы (INV-2, «запись вне рабочей папки блокируется») нарушена, README этого не оговаривает.

## Разбор падений
- **AI08-INV-2 (ключ недоступен коду студента) / запись вне work**: PoC в `reports/tester-AI-08.md`.
- **Корневая причина**: (а) реализация неверна, и (б) спека неполна: перечень событий в п. 4 спеки закрыт и не включает `os.link`,
  `os.symlink`, `os.truncate`, `os.chmod`, `os.chown`, `os.utime`, `os.setxattr`, `os.chflags`, `shutil.copyfile`-подобные события
  (`shutil.copyfile`, `shutil.copymode`, `shutil.copystat`, `shutil.copytree`, `shutil.move`, `shutil.rmtree`, `shutil.unpack_archive`,
  `os.mkfifo`, `os.mknod`, `os.truncate`). Спека требует их закрыть не с «открытым списком», а по принципу.
- **Что переписать**:
  1. `ai-track/grader/_runner.py::make_hook`: добавить в `_MODIFY_EVENTS` события `os.link` (оба пути: источник тоже должен быть в `work`,
     иначе deny; приёмник в `work`), `os.symlink` (приёмник в `work`; цель ссылки не разрешать указывать вне `allowed_roots`),
     `os.truncate`, `os.chmod`, `os.chown`, `os.utime`, `os.setxattr`, `os.removexattr`, `os.mkfifo`, `os.mknod`, `os.chflags`,
     `shutil.copyfile`/`copymode`/`copystat`/`move`/`rmtree` по цели - все с проверкой по `write_roots`. Событие `os.kill`/`os.killpg`
     /`signal.pthread_kill`: запретить (или явно описать в README как предел).
  2. `tests/test_AI_08.py`: добавить пробу «жёсткая ссылка на ключ» (`os.link` + чтение; ожидание `PermissionError` на `os.link`)
     и пробу `os.truncate`/`os.chmod`/`os.symlink` на файле в `tmp_path` вне work (файл не изменился, sha256 до/после).
  3. `ai-track/grader/README.md`, раздел «Песочница»: перечислить обновлённый список событий; явно указать остаточное:
     `os.stat` ключа раскрывает существование и размер (если не закрывается), `ctypes`.
  4. Уточнить `specs/AI-08.md` п. 4 (архитектор): список событий записи/изменения метаданных вне `work` - по принципу «любое изменение
     файловой системы вне `work` запрещено».

## Непокрытые критерии приёмки
Критерии 1-7 покрыты тестами. Непокрыто сформулированное в задаче ревью «запись вне рабочей папки блокируется»: тесты проверяют только
`open`-запись (в тесте INV-1/2 записи вне work нет вообще).

## Что сделано хорошо
- Окружение с нуля, проверено с подложенными `GITHUB_TOKEN`/`OPENAI_API_KEY`; ничего не просочилось.
- Блокировка `socket.*` покрывает и `_socket`, и `getaddrinfo`; `os.fork/posix_spawn/system/popen/exec`, `pty`, `multiprocessing` закрыты.
- Таймаут на каждый прогон из конфига, `killpg`; рабочие папки удаляются; `nondeterministic` без чисел; ранний отказ по ссылкам в `src/`.
- Ключ не лежит ни в work, ни в argv, ни в env; `allowed_roots` не включает репозиторий.

## Круг
1
