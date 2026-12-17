# AudioStream — Лабораторная работа № 7 (CI/CD в GitHub Actions)

Конвейер CI/CD описан в корне репозитория в `.github/workflows/lab7-ci.yml` (копия в `LAB7/lab7-ci.yml`) и выполняется на self-hosted runner `zaycev-debian12-runner` (метка `zaycev-lab7`) на целевой ВМ Debian 12.

## Реализованное изменение (вариант 4 — AudioStream)

- Добавлена сортировка каталога треков (`sort`: по оценке, по названию А→Я, по длительности ↓ / ↑).
- Добавлен расчёт и отображение общей длительности отфильтрованных треков (`Общая длительность: N сек`).
- Добавлен индикатор окружения развёртывания (`CI/CD: staging` / `CI/CD: production`) и поле `env` в `/health`.
- Добавлены автоматические тесты `tests/test_lab7.py` (`pytest` + `FastAPI TestClient` + временная БД PostgreSQL 15).

## Этапы Pipeline

1. **build** — сборка образа `zaycev/audiostream:<SHA>` на базе `enbaka/audiostream:2.0`.
2. **test** — запуск 5 автотестов `pytest` в изолированном временном Compose-проекте `zaycev-test-<RUN_ID>` с последующим удалением контейнеров и томов.
3. **deploy** — автоматическое развёртывание через `docker compose up -d --wait` и HTTP-проверка:
   - ветка `dev` → контур `staging`, порт `18073` (`http://192.168.0.28:18073/`);
   - ветка `main` → контур `production`, порт `18074` (`http://192.168.0.28:18074/`).
