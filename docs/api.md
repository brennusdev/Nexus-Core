# API

## Base

No desenvolvimento, a API usa `http://localhost:8000`. Em produção, configure o domínio do serviço no frontend.

## Autenticação

- `POST /auth/register`
- `POST /auth/login`
- `POST /auth/refresh`
- `GET /auth/me`
- `POST /auth/logout`

## Recursos

- `GET|POST|PUT|DELETE /tasks`
- `GET|POST|PUT|DELETE /goals`
- `GET|POST|PUT|DELETE /notes`
- `GET|POST|PUT|DELETE /projects`

## Operação

- `GET /health`
- `GET /version`
- `GET /metrics`
- `GET /integrations/redis/health`
- `POST /ai/chat`

As rotas protegidas exigem `Authorization: Bearer <token>`.

