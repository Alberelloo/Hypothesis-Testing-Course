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

---

# Круг 2 (коммит d8c3158)

## Вердикт
FAIL

## Что закрыто (подтверждено PoC на временных копиях; ключ репозитория sha256 не изменился)
`os.link`/`os.symlink` (в том числе внутри work), `os.truncate`/`chmod`/`chown`/`utime`/`setxattr`, `os.replace`/`remove`, `shutil.*`,
`os.kill` родителю и `killpg`, dir_fd-обходы (`rename`/`unlink`/`mkdir`/`fchdir` с дескриптором каталога), `mkfifo`/`mknod`/`pidfd_open`
удалены. `poc.py`, `poc2.py` — без утечек и без изменений вне work.

## Почему FAIL
1. **Новый обход на чистом Python, не названный пределом: запись вне work через `sqlite3`.**
   `sqlite3.connect(T + "/evil.db").execute("create table a(b)")` создаёт файл вне work (`ls T` -> `evil.db`); sqlite открывает файл в C, событие
   `open` не возникает, а событие `sqlite3.connect` хук не проверяет. Аналогично `_posixshmem.shm_open("/x", O_CREAT|O_RDWR)` создаёт
   объект в `/dev/shm` вне work (пережил прогон; мной удалён). README про `sqlite3`/`shm_open` молчит; «нативный код» в README относится к
   `ctypes`/C-расширениям, а это стандартные модули stdlib. Принцип «ФС вне work не меняется» (решение формана 1) нарушен.
   - Корневая причина: (а) реализация: `_runner.make_hook`.
   - Что сделать: в `hook` обработать событие `sqlite3.connect` (args[0] — путь: `":memory:"` и `""` допустимы, прочее — только внутри work
     и без `..`), заблокировать `_posixshmem.shm_open`/`shm_unlink` (в `_REMOVED` для `_posixshmem`/`multiprocessing.shared_memory`, либо событие
     `shared_memory.__init__`/`__repr__` не подходит — удалять функции). Тест: две пробы в `tests/test_AI_08.py` (файл вне work не создан;
     `/dev/shm` без новых имён). Либо явно вписать в README, раздел «Песочница», как предел с причиной - но так как закрытие стоит одной
     строки, закрыть предпочтительнее.
2. **Негерметичный тест `clean` (подтверждено).** `grader_dirs()` читает глобальный `tempfile.gettempdir()` (`tests/test_AI_08.py:46`,
   фикстура `clean`, строки 69-74). Воспроизведение: параллельно создавать/удалять `/tmp/grader-foreign-*` -> `21 passed, 6 errors` на шаге `clean`.
   Любой другой агент/pytest, гоняющий грейдер, ломает тест. Корневая причина: (в) тест неверен.
   - Что переписать: `tests/test_AI_08.py`, фикстура `clean` и `grader_dirs()`: собственный каталог запуска — `monkeypatch.setenv("TMPDIR", str(tmp_path/"tmp"))`
     + `monkeypatch.setattr(tempfile, "tempdir", None)` (чтобы `mkdtemp` в `execute._run_once` взял его), и проверять `glob("grader-*")` именно в нём
     (пусто после `execute`). Строка 226 (`Path(tempfile.gettempdir()) / "grader-xyz"`) тоже должна использовать этот каталог. То же проверить
     в `tests/test_AI_09.py`, если есть зависимость от глобального `/tmp`.

## Остаточное (не блокирует, в README уже или принять)
`os.stat` ключа (размер/существование) — документировано; `ctypes` — предел.

## Круг
2. Если FAIL повторится на круге 3, эскалация форману.

---

# Круг 3 (коммит 4a6248d)

## Вердикт
PASS

## Проверка по существу
- **sqlite3/_posixshmem.** `poc3.py` (на временных копиях): `sqlite3.connect`, `_posixshmem.shm_open/unlink` -> `ImportError: песочница грейдера: import ...`;
  в каталоге-цели нет `evil.db`, `/dev/shm` без новых имён. Закрыто.
- **Герметичность `clean`.** Фикстура работает в собственном `TMPDIR` теста; при параллельном создании/удалении `/tmp/grader-foreign-*`
  `tests/test_AI_08.py` -> 32 passed. Закрыто. Ключ репозитория не изменился.
- **(1) subprocess/_posixsubprocess: утверждение форману НЕ подтверждается полностью.** `subprocess.Popen`, `os.system`, `posix_spawn`, `fork`, `exec*`,
  `pty`, `multiprocessing` блокируются. Но прямой вызов `_posixsubprocess.fork_exec([b"/bin/touch", path], [b"/bin/touch"], True, (), None, None, -1,-1,-1,-1,-1,-1, r, w,
  False, False, -1, None, None, None, -1, None, False)` (`r, w = os.pipe()`) порождает процесс без аудит-события (PoC `rv08/poc4.py`: файл `forked` создан вне work,
  статус `ok`). Это уже названо пределом в README (строки 115-119), поэтому по правилу ревью не FAIL. Дёшево закрывается и желательно в следующем
  заходе (не требование круга): в `remove_unaudited` после взвода хука подменить `_posixsubprocess.fork_exec` и `subprocess._fork_exec` на функцию,
  бросающую `PermissionError` (Popen и так запрещён хуком, pandas при импорте только ссылается на модуль).
- **(2) ctypes: предел, ужесточение неполно, требованием круга не является.** Проверено на фикстуре `correct`: единственное событие `ctypes.*` за прогон —
  `ctypes.dlopen(None)` из `import ctypes` (`PyDLL(None)` в `ctypes/__init__.py:472`); при блокировке `ctypes.*` кроме первого такого `dlopen` фикстура
  проходит (`EXIT 0`, ничего не заблокировано), а `CDLL(None)`, `pythonapi.<имя>`, `cdll.LoadLibrary` -> `PermissionError`. Однако полностью класс это
  не закрывает: `ctypes.memmove(<адрес>, <адрес>, n)` по целым адресам и вызов `CFUNCTYPE(...)(addr)` не генерируют аудит-событий
  (`memmove` отработал, вызов по адресу дошёл до нативного кода — сегфолт в пробе), т. е. запись в память интерпретатора остаётся. Поэтому
  правка «одна строка, закрывает» неверна: это снижение случайности, не граница. Оставлено пределом; хук `dlopen/dlsym` — опционально, с
  оговоркой в README, что он не закрывает `memmove`.

## Что сделано хорошо
Запрет импорта через событие `import` с `ImportError` (необязательные импорты библиотек деградируют штатно); герметичная фикстура `clean`;
README честно перечисляет оставшиеся пределы, включая `_posixsubprocess.fork_exec`.

## Круг
3. Эскалации не требуется: все незадокументированные обходы закрыты. Остаточное (fork_exec, ctypes) — в `docs/PROGRESS.md` как заметка.
