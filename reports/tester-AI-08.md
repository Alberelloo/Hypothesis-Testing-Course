# Тестер AI-08 (прогон ревьюера)

- `pytest -v tests/test_AI_08.py`: 16 passed, 13.3 с. `test_AI_05/06/07`, `test_AI_core_untouched` (not slow): 81 passed.
- INV-6: изменений существующих файлов `tests/` нет.
- Пробы обхода (скрипт `/tmp/claude-0/s/784499173140/scratchpad/rv08/poc.py`, родитель с `GITHUB_TOKEN`, `OPENAI_API_KEY`):
  - Заблокированы (PermissionError): `os.open`, `pathlib`, `io.open`, `_io.open`, `/proc/self/root`, относительный путь, symlink-then-open,
    `shutil.copy`, `os.system`, `posix_spawn`, `os.popen`, `execv`, `fork`, `pty`, `multiprocessing`, `socket`, `_socket`, `socketpair`,
    `getaddrinfo`, `urlopen`, запись вне work (`open`/`os.open`/`pathlib`), `listdir`/`glob` ключа, `chdir`+относительный `open`, `/etc/passwd`.
  - Переменные родителя в окружение не попали (имена только из белого списка).
  - НЕ заблокированы:
    1. `os.link(KEY, "k.json"); open("k.json").read()` -> прочитано содержимое ключа (`'{\n  "'...`). Жёсткая ссылка в work обходит проверку корней.
    2. `os.truncate(KEY, 0)` -> выполнено, ключ в репозитории обнулён (мной восстановлен `git checkout`). `os.chmod(KEY, 0o777)` -> выполнено.
    3. `os.symlink("/tmp", "/tmp/pwn_rv08e")` -> создана ссылка вне work (удалена мной).
    4. `os.kill(os.getppid(), 0)` разрешён (процесс грейдера доступен сигналам).
    5. `os.stat(KEY)` отдаёт существование и размер ключа.
  - Ни один из пунктов 1-5 в README не назван пределом (README называет только `ctypes`/нативный код).
