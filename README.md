# Редакция онлайн-издания

[![CI/CD](https://github.com/bivaettttt/rpp-rgz-17/actions/workflows/pipeline.yml/badge.svg)](https://github.com/bivaettttt/rpp-rgz-17/actions/workflows/pipeline.yml)

РГЗ по РПП, вариант 17. API управления жизненным циклом статьи.

## Запуск

```sh
export POSTGRES_PASSWORD=$(python3 -c 'import secrets; print(secrets.token_hex(24))')
docker compose up -d --build
```

Сохраните пароль в окружении для последующих запусков с тем же томом. Документация API: http://localhost:8000/docs. Проверка БД: http://localhost:8000/health.

```sh
curl -X POST http://localhost:8000/api/v1/articles -H 'Content-Type: application/json' -H 'X-Role: author' -H 'X-Actor: Автор' -d '{"title":"Статья","text":"Текст","author_name":"Автор"}'
```

Вызов действия `POST /api/v1/articles/{id}/actions/submit` с теми же заголовками и телом `{}`. Иные действия и условия описаны в `docs/transitions.md`.

Остановка: `docker compose down` (данные сохраняются в томе `pgdata`).
