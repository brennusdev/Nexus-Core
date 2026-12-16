# Arquitetura

## Visão geral

O Nexus Core usa uma arquitetura em camadas:

1. Frontend estático em HTML, CSS e JavaScript.
2. API REST em FastAPI.
3. Serviços de autenticação, recursos, integrações e observabilidade.
4. PostgreSQL como persistência principal.
5. Redis para infraestrutura opcional, cache e operações distribuídas.

## Frontend

Os módulos do frontend são páginas estáticas e renderizadores JavaScript. Dados locais são isolados por conta. Quando a API está disponível, tarefas, metas, notas e projetos podem ser sincronizados.

## Backend

O backend separa inicialização, modelos, API, serviços e migrations:

- `App/main.py`: aplicação, middleware e health checks.
- `App/api/`: endpoints REST.
- `App/core/`: configuração, banco e segurança.
- `App/models/`: modelos persistidos.
- `App/services/`: integrações e lógica operacional.
- `migrations/`: alterações versionadas do banco.

## Segurança

- Autenticação JWT.
- Refresh tokens rotacionados.
- MFA TOTP ou e-mail.
- Recursos isolados por `user_id`.
- Secrets fornecidos exclusivamente por ambiente.

