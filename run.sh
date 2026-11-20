#!/bin/bash
# Запуск тестів однією командою:  ./run.sh            (усі)
#                                 ./run.sh -k SAF01   (вибрані)
cd "$(dirname "$0")"
if ! nc -z 127.0.0.1 4723 2>/dev/null; then
  echo "▶ Запускаю Appium (лог: ~/appium.log)…"
  appium --log ~/appium.log >/dev/null 2>&1 &
  for i in $(seq 1 30); do nc -z 127.0.0.1 4723 2>/dev/null && break; sleep 1; done
fi
source .venv/bin/activate
pytest "$@"
