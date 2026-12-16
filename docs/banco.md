# Banco de dados

## Tecnologia

O projeto usa PostgreSQL em produção e SQLite pode ser usado em ambientes de teste.

## Principais entidades

- Usuários.
- Refresh tokens e sessões.
- Tarefas.
- Metas.
- Notas.
- Projetos.
- Notificações.
- Registros de auditoria.

## Migrations

Dentro de `Backend/`:

```bash
alembic upgrade head
```

As migrations devem ser criadas para toda alteração persistente de modelo.

