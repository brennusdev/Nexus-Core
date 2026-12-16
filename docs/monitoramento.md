# Monitoramento

## Prometheus

O endpoint `/metrics` expõe contadores HTTP por processo. Para ambiente local:

```bash
docker compose up -d backend prometheus grafana
```

- Prometheus: `http://localhost:9090`
- Grafana: `http://localhost:3000`
- Credencial inicial do Grafana: `admin` / `admin`

## Produção

Configure um scraper externo para coletar `/metrics`. Use alertas para:

- Taxa de respostas 5xx.
- Latência elevada.
- PostgreSQL indisponível.
- Redis indisponível.
- Falhas de health check.

Sentry pode complementar rastreamento de erros com `SENTRY_DSN`. Slack e Discord recebem alertas de 5xx configurados pelas variáveis `SLACK_WEBHOOK_URL` e `DISCORD_WEBHOOK_URL`.
