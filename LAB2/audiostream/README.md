# AudioStream — локальный аудио-стриминг и медиатека

Веб-приложение на стеке **Python 3.11 + FastAPI + SQLAlchemy + Jinja2 + PostgreSQL 15**.

## Возможности
- Хранение аудиофайлов (`.wav`, `.mp3`, `.ogg`, `.flac`, `.m4a`) в локальной директории `media/audio/` и метаданных (название, исполнитель, альбом, жанр, оценка 1–5, заметка, длительность) в PostgreSQL.
- Потоковое воспроизведение через `GET /stream/{track_id}` во встроенном HTML5-плеере.
- Загрузка новых треков (`POST /tracks/upload`), динамический поиск и фильтрация по жанру и минимальной оценке (`GET /`), редактирование оценки и заметки на странице каталога (`POST /tracks/{id}/update`), удаление трека из БД и файлового хранилища (`POST /tracks/{id}/delete`).
- JSON API (`GET /api/tracks`) и интерактивная OpenAPI-документация (`/docs`).

## Запуск на Debian 12
```bash
cp .env.example .env
# Укажите реальный пароль БД в .env
python3 -m venv audiostream-venv
source audiostream-venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000
```
