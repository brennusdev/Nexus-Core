# Configuração

## Desenvolvimento

```bash
docker compose up --build
```

## Variáveis essenciais

- `ENVIRONMENT`
- `SECRET_KEY`
- `DATABASE_URL`
- `CORS_ORIGINS`
- `REDIS_URL`
- `AI_API_URL`
- `AI_API_KEY`
- `AI_MODEL`

## Integrações

- GitHub OAuth: `GITHUB_CLIENT_ID`, `GITHUB_CLIENT_SECRET`, `GITHUB_REDIRECT_URI`.
- Spotify OAuth: `SPOTIFY_CLIENT_ID`, `SPOTIFY_CLIENT_SECRET`, `SPOTIFY_REDIRECT_URI`.
- E-mail: `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM`.
- Observabilidade: `SENTRY_DSN`, `SLACK_WEBHOOK_URL`, `DISCORD_WEBHOOK_URL`.

Nunca coloque secrets em arquivos versionados.
