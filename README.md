# 🚀 Nexus Core

> Plataforma pessoal de inteligência, produtividade e desenvolvimento contínuo.

## 📌 Sobre o Projeto

O **Nexus Core** é uma plataforma desenvolvida para centralizar, monitorar e analisar o desenvolvimento pessoal e profissional do usuário.

O sistema transforma atividades como **estudos, projetos, hábitos, metas, exercícios, leituras e outras atividades** em dados organizados, permitindo acompanhar métricas, identificar padrões de desempenho e visualizar a evolução ao longo do tempo.

A proposta é transformar o desenvolvimento diário em um processo **mensurável, analisável e orientado por dados**.

---

## 🎯 Objetivo

O Nexus Core foi criado para responder a três perguntas principais:

* **O que estou fazendo?**
* **Como estou evoluindo?**
* **O que deveria priorizar agora?**

Em vez de funcionar apenas como uma lista de tarefas, o Nexus utiliza os dados registrados pelo usuário para gerar uma visão integrada de sua evolução.

---

## 🧠 Principais Funcionalidades

### 📊 Dashboard

Centralização dos principais indicadores do sistema:

* Progresso diário
* Metas
* Hábitos
* Atividades recentes
* Projetos
* Estatísticas
* Conquistas
* Alertas

### 📈 Analytics

Sistema de análise responsável por transformar os dados registrados em indicadores de desempenho.

Exemplos:

* Consistência
* Produtividade
* Evolução semanal
* Evolução mensal
* Taxa de conclusão
* Streaks
* Comparação entre períodos
* Tendências de desempenho

### 🎯 Goals

Gerenciamento de objetivos de curto, médio e longo prazo.

Cada objetivo pode possuir:

* Descrição
* Prazo
* Prioridade
* Status
* Progresso
* Histórico
* Métricas relacionadas

### 🔄 Habits

Sistema de acompanhamento de hábitos e consistência.

Exemplos:

* Estudos
* Leitura
* Exercícios
* Idiomas
* Desenvolvimento de projetos
* Revisões

### 🧬 Life OS

Painel local para organizar rotinas e hábitos, registrar check-ins diários de sono, hidratação, movimento, humor e energia, definir metas pessoais e visualizar o progresso semanal. A pessoa pode ativar ou desativar sugestões de apoio para dias difíceis, identificados por humor/energia baixos ou duas ou mais metas pessoais não atingidas; pode escolher cada ação sugerida sem que a rotina seja alterada automaticamente. Notificações do navegador são opcionais, dependem de permissão e aparecem enquanto o Life OS está aberto. Os registros ficam no navegador e não substituem orientação de profissionais de saúde.

### 🗂️ Projects

Gerenciamento dos projetos em desenvolvimento, permitindo acompanhar:

* Status
* Progresso
* Tecnologias
* Tarefas
* Histórico de desenvolvimento
* Atualizações
* Métricas

### 🛠️ Project Generator

O gerador oferece templates iniciais para aplicações web, SaaS/dashboards, APIs e projetos full-stack. É possível criar um dashboard inicial por projeto, ativar módulos padrão, adicionar funcionalidades personalizadas, vincular uma URL de repositório existente e exportar a configuração em JSON. Projetos sincronizam com a API quando há sessão válida; o navegador mantém os dados locais como fallback e backup. Com GitHub OAuth configurado, o usuário pode conectar sua conta e criar repositórios públicos ou privados diretamente a partir de um projeto.

### 🔔 Intelligent Notifications

Sistema responsável por identificar eventos importantes e gerar notificações.

Exemplos:

* Metas próximas do vencimento
* Hábitos interrompidos
* Atividades atrasadas
* Conquistas desbloqueadas
* Mudanças relevantes nas métricas

### ⚡ Command Palette

Sistema de acesso rápido através de comandos.

Atalho planejado:

`Ctrl + K`

Permite pesquisar rapidamente:

* Projetos
* Tarefas
* Hábitos
* Metas
* Notas
* Configurações
* Módulos

### 🎯 Focus Mode

Modo destinado à concentração.

Ao ser ativado, o sistema reduz informações secundárias e destaca apenas:

* Tarefa atual
* Objetivo
* Cronômetro
* Progresso
* Informações essenciais

### 🏆 Achievement System

Sistema de conquistas baseado na evolução do usuário.

Exemplos:

* Primeiro projeto concluído
* 7 dias consecutivos
* 30 dias consecutivos
* Primeira meta concluída
* 100 atividades realizadas
* Determinado número de commits

### 🧠 AI Insights

Camada de inteligência responsável por analisar os dados do sistema e produzir insights.

Exemplos:

* Resumo diário
* Tendências
* Recomendações
* Alertas
* Identificação de padrões
* Sugestões de prioridades

### 🕒 Activity Timeline

Histórico cronológico das atividades realizadas.

Pode registrar:

* Estudos
* Projetos
* Commits
* Exercícios
* Leituras
* Hábitos
* Metas concluídas
* Conquistas

### 🩺 System Health

Centro de monitoramento da aplicação.

Permite acompanhar:

* API
* Banco de dados
* Serviços
* Integrações
* Jobs
* Logs
* Status da aplicação

---

## 🏗️ Arquitetura

O projeto foi estruturado visando separação de responsabilidades e possibilidade de evolução.

```text
Nexus Core/
├── Frontend/              # Site estático multipágina (HTML, CSS e JavaScript)
│   ├── index.html         # Entrada do site
│   └── js/
│       ├── config.js      # URL da API
│       ├── app.js         # Login e cadastro
│       └── ...
├── Backend/               # API FastAPI, persistência e autenticação
│   ├── App/
│   │   ├── api/
│   │   ├── core/
│   │   ├── models/
│   │   ├── schemas/
│   │   └── services/
│   └── migrations/        # Migrações Alembic
├── docs/
├── docker-compose.yaml
└── vercel.json            # Publica Frontend/ como diretório estático
```

O frontend e a API são deploys separados: o Vercel publica somente os arquivos estáticos em `Frontend/`; o FastAPI e o PostgreSQL precisam ser hospedados/configurados separadamente.

---

## 🛠️ Tecnologias

### Backend

* Python
* API REST
* FastAPI
* Pydantic

### Frontend

* HTML5
* CSS3
* JavaScript
* Layout responsivo para celulares, tablets e desktops

### Database

* SQL
* PostgreSQL

### DevOps

* Docker
* Docker Compose
* Git
* GitHub

### Qualidade e observabilidade

* Pytest
* Logging
* Health Checks
* Métricas
* Monitoramento

### Inteligência Artificial

* Integração com modelos de IA
* Geração de insights
* Análise de dados
* Recomendações personalizadas

---

## 📊 Métricas

O Nexus Core trabalha com métricas para transformar atividades em indicadores objetivos.

### Produtividade

* Atividades concluídas
* Taxa de conclusão
* Tempo dedicado
* Atividades atrasadas

### Consistência

* Streak atual
* Melhor streak
* Frequência de hábitos
* Dias ativos

### Desenvolvimento

* Projetos ativos
* Projetos concluídos
* Tecnologias utilizadas
* Evolução por período

### Metas

* Metas concluídas
* Metas em andamento
* Metas atrasadas
* Percentual médio de progresso

---

## 🔐 Segurança

O projeto considera desde sua arquitetura inicial aspectos relacionados à segurança:

* Autenticação
* Autorização
* Validação de dados
* Proteção de informações
* Controle de acesso
* Variáveis de ambiente
* Gerenciamento seguro de credenciais

---

## 🧪 Testes

A aplicação utiliza testes automatizados para validar seus principais componentes.

```text
tests/
├── unit/
├── integration/
└── e2e/
```

O objetivo é reduzir regressões e aumentar a confiabilidade da aplicação conforme novas funcionalidades são adicionadas.

Os fluxos de login, dashboard e recuperação visual de senha são cobertos por testes E2E Playwright. A API é isolada com mocks para que esses testes não dependam de credenciais nem de serviços externos.

```bash
npm ci
npx playwright install chromium
npm run test:e2e
```

O workflow de GitHub Actions executa esses testes em pull requests e pushes.

Os 16 widgets do dashboard são montados como componentes reutilizáveis `nexus-widget`, com regiões acessíveis nomeadas pelos próprios títulos. Listas usam `NexusWidgets.renderList` para padronizar a renderização e estados vazios. Os resumos de tarefas e metas refletem os dados da conta; tempo de foco e atividades recentes são registrados no armazenamento local isolado por conta e navegador, sem sincronização entre dispositivos.

---

## 🐳 Docker

O projeto utiliza Docker para facilitar a padronização do ambiente de desenvolvimento.

```bash
docker compose up --build
```

Isso inicia PostgreSQL e Redis e aplica `alembic upgrade head` antes de iniciar a API. Em desenvolvimento fora do Docker, aplique as migrations com `alembic upgrade head` dentro de `Backend/`. Em producao, configure `REDIS_URL`; a API recusa iniciar sem essa configuracao e o health check retorna indisponibilidade quando Redis configurado nao responde.

### Monitoramento e alertas

`GET /metrics` expõe métricas Prometheus por processo para contagem e duração de requisições HTTP. Configure o scraper para coletar esse endpoint e alerte no seu provedor quando houver aumento de respostas 5xx. Opcionalmente, defina `SLACK_WEBHOOK_URL` e/ou `DISCORD_WEBHOOK_URL` para receber alertas automáticos quando o limite `ALERT_5XX_THRESHOLD` (padrão: 5 respostas em 5 minutos) for atingido; os avisos têm intervalo mínimo de cinco minutos. `SENTRY_DSN` habilita captura de erros e rastreamento de 10% das transações quando configurado. Os contadores Prometheus são locais ao processo e reiniciam quando a instância é reiniciada.

## 🚀 Deploy do frontend na Vercel

Importe o repositório na Vercel usando a raiz do projeto como **Root Directory** (não selecione `Backend/`). O `vercel.json` desativa a detecção automática de frameworks, desativa o comando de build e define `Frontend/` como diretório de saída; como essa pasta contém `index.html`, a URL raiz passa a abrir a tela de login em vez de retornar `NOT_FOUND` ou procurar `App/main.py` na raiz.

Se o projeto Vercel já existir, confirme em **Settings → Build and Deployment** que **Root Directory** é a raiz do repositório. O `vercel.json` força o preset **Other**; não configure o projeto como FastAPI.

A Vercel publica apenas o frontend. Para login e cadastro funcionarem em produção:

1. Crie um Blueprint no Render a partir deste repositório e revise os recursos antes de confirmar. O `render.yaml` cria o PostgreSQL e o serviço FastAPI, conecta a API ao banco, executa as migrações Alembic e define o domínio informado como origem CORS; a chave JWT é gerada pelo Render.
2. Este Blueprint usa o plano gratuito de PostgreSQL, que é temporário e pode expirar após 30 dias. Não use esse banco para guardar dados permanentes; faça upgrade para um plano persistente antes de produção.
3. O frontend usa `https://nexus-core-api.onrender.com` como endereço padrão da API em produção, correspondente ao nome do serviço deste Blueprint. Se o Render atribuir outro domínio ou você usar um domínio próprio, atualize `productionApiUrl` em `Frontend/js/config.js` e publique novamente na Vercel. Em desenvolvimento local, o frontend usa `http://localhost:8000`.
4. Configure `ENVIRONMENT=production`, `REDIS_URL` com a URL de uma instancia Redis e `CORS_ORIGINS` com as origens HTTPS exatas do frontend no serviço Render. `SECRET_KEY` deve ser uma chave aleatória exclusiva com pelo menos 32 caracteres; o Blueprint gera esse valor. Não copie a chave de exemplo para produção.
5. Para criação de repositórios, configure uma GitHub OAuth App com callback `https://<dominio-da-api>/integrations/github/callback` e preencha `GITHUB_CLIENT_ID`, `GITHUB_CLIENT_SECRET` e `GITHUB_REDIRECT_URI` no Render. Configure também `FRONTEND_BASE_URL` para o domínio publicado do frontend. O usuário conecta sua conta pelo Project Generator; o token OAuth é guardado cifrado e usado para criar repositórios públicos ou privados.
6. Verifique `https://<url-do-servico-render>/health`, `/version` e `/docs`. O health deve indicar `healthy` e `database: up`; `/version` deve identificar `Nexus Core API` e `/docs` deve exibir a documentação FastAPI. Se `/version` ou `/docs` retornar 404, confira se o domínio está associado ao serviço deste repositório, com `Backend/` como diretório raiz e a branch correta; o arquivo `render.yaml` não altera a associação de um serviço Render já existente.

### Variáveis externas do Render

O Blueprint já declara as variáveis para SMTP, Spotify, IA e observabilidade. Configure os valores secretos diretamente no painel do Render, sem gravá-los no repositório:

- GitHub: `GITHUB_CLIENT_ID`, `GITHUB_CLIENT_SECRET`, `GITHUB_REDIRECT_URI`.
- Spotify: `SPOTIFY_CLIENT_ID`, `SPOTIFY_CLIENT_SECRET`, `SPOTIFY_REDIRECT_URI`.
- E-mail: `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM`, `EMAIL_CONFIRM_URL` e `PASSWORD_RESET_URL`.
- IA: `AI_API_KEY`, `AI_API_URL` e `AI_MODEL`.
- Redis: `REDIS_URL`.
- Alertas: `SLACK_WEBHOOK_URL`, `DISCORD_WEBHOOK_URL`, `SENTRY_DSN` e `ALERT_5XX_THRESHOLD`.

Para Spotify, registre como redirect OAuth no painel do Spotify exatamente a URL configurada em `SPOTIFY_REDIRECT_URI`. O callback da API retornará ao frontend usando `FRONTEND_BASE_URL`.

O cadastro e o login usam `POST /auth/register` e `POST /auth/login`. O endpoint `GET /auth/me` exige `Authorization: Bearer <token>` e é usado pelo frontend para confirmar a sessão antes de abrir o dashboard, as ferramentas ou a página de música. O access token expira conforme `ACCESS_TOKEN_EXPIRE_MINUTES`; o refresh token tem validade deslizante configurada por `REFRESH_TOKEN_EXPIRE_DAYS`, é rotacionado em `POST /auth/refresh` e seu valor anterior não pode ser reutilizado. A reutilização revoga a sessão. O painel de Segurança identifica sessões pelo navegador/sistema operacional, permite revogação individual ou de todas e configura MFA por TOTP ou e-mail. MFA por e-mail exige e-mail confirmado e SMTP (`SMTP_HOST`, `SMTP_FROM`, `SMTP_PORT` e, se necessário, credenciais); os códigos expiram em 10 minutos e têm limite de tentativas. Códigos de recuperação são armazenados apenas como hashes, usados uma vez e exibidos apenas quando gerados. O servidor guarda apenas o user-agent truncado, sem coletar endereço IP. Execute os testes de autenticação a partir de `Backend/` com `python -m pytest`.

Os dados locais do navegador são armazenados em espaços separados pelo ID estável da conta, em vez do nome de exibição. Ao entrar, se houver dados antigos sem titularidade confiável, a interface pede confirmação antes de movê-los para a conta atual; essa etapa apenas os isola no navegador, não os envia ao servidor. Tarefas, metas, notas e projetos possuem endpoints autenticados em `/tasks`, `/goals`, `/notes` e `/projects`; os registros são isolados por `user_id`. Na primeira sincronização, a interface também pede confirmação antes de importar esses dados. Cada conjunto pode importar até 1.000 registros e 2 MiB por chamada; o servidor valida todos e registra a chave de importação na mesma transação para que uma repetição não duplique os dados. O backup local não é apagado. Falhas de sincronização são exibidas na interface e os dados locais são preservados.

O endereço `localhost` é apenas para desenvolvimento local; ele aponta para o computador de cada visitante quando usado pelo navegador em produção. O plano gratuito do Render pode suspender o serviço após inatividade, causando demora na primeira requisição.

## 🤖 Continue com OmniRoute

O arquivo `.continue/config.yaml` usa a API OpenAI-compatible local do OmniRoute em `http://localhost:20128/v1` e o modelo `auto/best-chat`. O OmniRoute precisa estar rodando na mesma máquina do VS Code. Configure a chave localmente em `.continue/.env` usando `.continue/.env.example` como modelo; esse arquivo não deve ser versionado. A chave que estava anteriormente em `config.yaml` foi exposta no repositório e deve ser revogada/rotacionada.

---

## 📚 Documentação

A documentação do projeto será mantida em:

```text
docs/
```

Incluindo:

* Arquitetura
* API
* Banco de dados
* Decisões técnicas
* Fluxos
* Configuração
* Guia de desenvolvimento

---

## 🗺️ Roadmap

### Phase 1 — Foundation

* [x] Estrutura inicial
* [x] Dashboard
* [x] Perfil
* [x] Hábitos
* [x] Metas
* [x] Analytics

### Phase 2 — Productivity

* [x] Command Palette
* [x] Focus Mode
* [~] Timeline e atividade recente
* [x] Sistema de notificações
* [~] Achievement System básico

### Phase 3 — Intelligence

* [~] AI Insights locais no Second Brain
* [~] Nexus Assistant baseado em contexto e regras
* [~] Recomendações personalizadas
* [~] Análise preditiva local

### Phase 4 — Engineering

* [x] Testes E2E e unitários de autenticação e recursos
* [x] CI/CD para frontend e backend
* [~] Observabilidade
* [x] Health Center
* [x] Monitoramento local com Prometheus e Grafana
* [~] Otimização de performance

### Phase 5 — Scale

* [ ] Arquitetura preparada para escala
* [ ] Cache
* [ ] Processamento assíncrono
* [ ] Filas
* [ ] Microsserviços quando necessário

> Legenda: `[x]` concluído, `[~]` implementação parcial e `[ ]` pendente.

### Próximas atualizações prioritárias

1. Implementar Command Palette com o atalho `Ctrl + K`.
2. Expandir Timeline e regras de desbloqueio do Achievement System.
3. Conectar AI Insights e Nexus Assistant a um provedor de IA real.
4. Completar o Health Center e os painéis externos de observabilidade.
5. Adicionar testes de dashboard, Second Brain, Life OS, Focus Mode e sincronização.
6. Criar documentação técnica em `docs/` para arquitetura, API, banco e configuração.

---

## 💡 Filosofia

O Nexus Core foi construído sobre uma ideia simples:

> **Evolução que não é medida dificilmente pode ser analisada.**

O objetivo não é transformar produtividade em uma competição permanente, mas criar um sistema capaz de fornecer **visibilidade sobre o processo de desenvolvimento**.

---

## 📌 Status

🚧 **Em desenvolvimento**

O Nexus Core é um projeto em evolução contínua. Novas funcionalidades, melhorias arquiteturais e experimentos tecnológicos são adicionados progressivamente.

---

## 👨‍💻 Autor

Desenvolvido como projeto de estudo e portfólio em engenharia de software.

**Nexus Core — Build. Measure. Analyze. Evolve.**
