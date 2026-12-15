# Attendance Tracker

Веб-приложение для контроля посещаемости обучающихся.
Python (FastAPI), MySQL, HTML/CSS/JavaScript.

## Структура

- backend/ — сервер на FastAPI
- frontend/ — страницы сайта
- db/schema.sql — схема базы и тестовые данные
- docker-compose.yml — запуск MySQL одной командой
- .env — настройки подключения к базе (учебные)

## Запуск

1. Поднять базу данных:

   docker compose up -d

   (без Docker: установить MySQL, создать базу attendance и пользователя
   attendance с паролем из .env, выполнить db/schema.sql)

2. Запустить сервер:

   cd backend
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   uvicorn main:app --reload

3. Открыть http://127.0.0.1:8000

## Тестовый вход

Почта: teacher@college.ru
Пароль: teacher123