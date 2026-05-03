#!/bin/bash

# Запускаем API в фоновом режиме
python -m uvicorn api:app --host 0.0.0.0 --port 8000 &

# Ждём 3 секунды, чтобы API успел запуститься
sleep 3

# Запускаем бота
python bot.py