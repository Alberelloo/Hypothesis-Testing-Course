# Образ для полного офлайн-прогона AI-цикла курса.
# Собирается один раз: git нужен раздаче и снимку, зависимости — грейдеру и репетиции.
# Сборка: docker build -t ai-track-runner -f ai-track/testbench/Dockerfile .
FROM python:3.12-slim

RUN apt-get update \
 && apt-get install -y --no-install-recommends git ca-certificates \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /w

# Зависимости ставим в образ, чтобы прогон не ходил в сеть.
COPY ai-track/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt \
 && rm -f /tmp/requirements.txt

# Репозиторий монтируется в /w при запуске.
CMD ["bash"]
