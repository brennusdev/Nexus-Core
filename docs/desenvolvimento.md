# Desenvolvimento

## Frontend

Os arquivos estáticos ficam em `Frontend/`. Os testes E2E usam Playwright.

```bash
npm ci
npx playwright install chromium
npm run test:e2e
```

## Backend

```bash
cd Backend
python -m pytest -q
python -m compileall -q App
```

## Cobertura mínima

A meta inicial é de 80% de cobertura das regras críticas de autenticação, recursos e observabilidade. Novos fluxos devem incluir ao menos um teste positivo e um negativo.
