# Decisoes técnicas

## Frontend estático

HTML, CSS e JavaScript foram escolhidos para simplificar o deploy independente do backend.

## FastAPI

FastAPI oferece documentação OpenAPI, validação automática e suporte assíncrono.

## PostgreSQL

PostgreSQL é usado como fonte persistente principal por oferecer integridade referencial e migrations.

## Persistência local

O navegador mantém fallback e backup local. Dados locais são isolados por ID da conta.

## IA

O sistema mantém insights locais como fallback e pode utilizar o endpoint `/ai/chat` configurado por ambiente.
