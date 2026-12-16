const { expect, test } = require("@playwright/test");

const user = {
    id: 7,
    name: "Pessoa Nexus",
    email: "pessoa@example.com",
    email_verified: true,
    avatar_url: null,
    bio: null,
    totp_enabled: false,
    email_mfa_enabled: false,
    created_at: "2026-01-01T00:00:00"
};

test.beforeEach(async ({ page }) => {
    let emailMfaEnabled = false;
    let githubConnection = { configured: true, connected: true };
    let nextTaskId = 100;
    let sessions = [
        {
            id: "session-current",
            created_at: "2026-12-07T10:00:00",
            expires_at: "2027-01-06T10:00:00",
            user_agent: "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0 Safari/537.36",
            is_current: true
        },
        {
            id: "session-remote",
            created_at: "2026-12-06T10:00:00",
            expires_at: "2027-01-05T10:00:00",
            user_agent: "Mozilla/5.0 (X11; Linux x86_64) Firefox/130.0",
            is_current: false
        }
    ];

    await page.addInitScript(() => {
        window.NEXUS_API_URL = "http://127.0.0.1:8000";
    });

    await page.route("http://127.0.0.1:8000/**", async (route) => {
        const request = route.request();
        const pathname = new URL(request.url()).pathname;

        if (pathname === "/ai/chat" && request.method() === "POST") {
            await route.fulfill({
                contentType: "application/json",
                body: JSON.stringify({ message: "Resposta da IA configurada pelo Nexus Core." })
            });
            return;
        }

        if (pathname === "/auth/login" && request.method() === "POST") {
            const credentials = request.postDataJSON();
            if (credentials.email !== user.email || credentials.password !== "senha-segura-123") {
                if (credentials.email === "mfa@example.com" && credentials.password === "senha-segura-123") {
                    if (!credentials.email_code) {
                        await route.fulfill({
                            status: 202,
                            contentType: "application/json",
                            body: JSON.stringify({
                                mfa_required: "email",
                                message: "Enviamos um código para seu e-mail."
                            })
                        });
                        return;
                    }
                    if (credentials.email_code === "123456") {
                        await route.fulfill({
                            contentType: "application/json",
                            body: JSON.stringify({
                                access_token: "mock-access-token",
                                refresh_token: "mock-refresh-token",
                                token_type: "bearer",
                                user
                            })
                        });
                        return;
                    }
                    await route.fulfill({
                        status: 401,
                        contentType: "application/json",
                        body: JSON.stringify({ detail: "Código de dois fatores inválido ou expirado." })
                    });
                    return;
                }
                await route.fulfill({
                    status: 401,
                    contentType: "application/json",
                    body: JSON.stringify({ detail: "E-mail ou senha inválidos." })
                });
                return;
            }
            await route.fulfill({
                contentType: "application/json",
                body: JSON.stringify({
                    access_token: "mock-access-token",
                    refresh_token: "mock-refresh-token",
                    token_type: "bearer",
                    user
                })
            });
            return;
        }

        if (pathname === "/auth/password/reset/request" && request.method() === "POST") {
            await route.fulfill({
                status: 202,
                contentType: "application/json",
                body: JSON.stringify({
                    message: "Se o e-mail estiver cadastrado, enviaremos instrucoes de recuperacao."
                })
            });
            return;
        }

        if (pathname === "/auth/password/reset/confirm" && request.method() === "POST") {
            await route.fulfill({ status: 204 });
            return;
        }

        if (pathname === "/integrations/github/status" && request.method() === "GET") {
            await route.fulfill({ contentType: "application/json", body: JSON.stringify(githubConnection) });
            return;
        }

        if (pathname === "/integrations/github/authorize" && request.method() === "GET") {
            await route.fulfill({
                contentType: "application/json",
                body: JSON.stringify({ authorize_url: "https://github.com/login/oauth/authorize?state=mock" })
            });
            return;
        }

        if (pathname === "/integrations/github/repositories" && request.method() === "POST") {
            const repository = request.postDataJSON();
            await route.fulfill({
                contentType: "application/json",
                body: JSON.stringify({
                    id: 501,
                    name: repository.name,
                    html_url: `https://github.com/pessoa/${repository.name}`,
                    clone_url: `https://github.com/pessoa/${repository.name}.git`
                })
            });
            return;
        }

        if (pathname === "/integrations/music/config" && request.method() === "GET") {
            await route.fulfill({
                contentType: "application/json",
                body: JSON.stringify({
                    provider: "spotify",
                    configured: true,
                    connected: false,
                    authorize_url: "/integrations/music/authorize"
                })
            });
            return;
        }

        if (pathname === "/integrations/music/authorize" && request.method() === "GET") {
            await route.fulfill({
                contentType: "application/json",
                body: JSON.stringify({ authorize_url: "https://accounts.spotify.com/authorize?state=mock" })
            });
            return;
        }

        if (pathname === "/tasks" && request.method() === "POST") {
            const task = request.postDataJSON();
            await route.fulfill({
                contentType: "application/json",
                body: JSON.stringify({
                    id: nextTaskId++,
                    title: task.title,
                    completed: task.completed,
                    created_at: new Date().toISOString()
                })
            });
            return;
        }

        if (pathname === "/auth/me") {
            await route.fulfill({
                contentType: "application/json",
                body: JSON.stringify({ ...user, email_mfa_enabled: emailMfaEnabled })
            });
            return;
        }

        if (pathname === "/auth/2fa/email/enable/request" && request.method() === "POST") {
            await route.fulfill({
                status: 202,
                contentType: "application/json",
                body: JSON.stringify({ message: "Enviamos um código para seu e-mail." })
            });
            return;
        }

        if (pathname === "/auth/2fa/email/enable/confirm" && request.method() === "POST") {
            emailMfaEnabled = true;
            await route.fulfill({ status: 204 });
            return;
        }

        if (pathname === "/auth/sessions" && request.method() === "GET") {
            await route.fulfill({ contentType: "application/json", body: JSON.stringify(sessions) });
            return;
        }

        if (pathname === "/auth/sessions/revoke-all" && request.method() === "POST") {
            sessions = [];
            await route.fulfill({ status: 204 });
            return;
        }

        const sessionMatch = pathname.match(/^\/auth\/sessions\/([^/]+)$/);
        if (sessionMatch && request.method() === "DELETE") {
            sessions = sessions.filter((session) => session.id !== sessionMatch[1]);
            await route.fulfill({ status: 204 });
            return;
        }

        if (/^\/(tasks|goals|notes|projects)$/.test(pathname)) {
            if (pathname === "/projects" && request.method() === "POST") {
                const project = request.postDataJSON();
                await route.fulfill({
                    contentType: "application/json",
                    body: JSON.stringify({
                        id: 41,
                        name: project.name,
                        description: project.description,
                        created_at: "2026-12-09T10:00:00"
                    })
                });
                return;
            }
            await route.fulfill({ contentType: "application/json", body: "[]" });
            return;
        }

        if (pathname === "/analytics/summary") {
            await route.fulfill({
                contentType: "application/json",
                body: JSON.stringify({ event_count: 0, events: {} })
            });
            return;
        }

        await route.fulfill({ contentType: "application/json", body: "{}" });
    });
});

test("login opens the dashboard with the authenticated user", async ({ page }) => {
    await page.goto("/index.html");
    await page.locator("#login-email").fill(user.email);
    await page.locator("#login-password").fill("senha-segura-123");
    await page.getByRole("button", { name: "Entrar no Nexus Core" }).click();

    await expect(page).toHaveURL(/dashboard\.html$/);
    await expect(page.locator("#welcomeName")).toHaveText("Pessoa");
    await expect(page.locator("nexus-widget.widget")).toHaveCount(16);
    await expect(page.getByRole("region", { name: /Tarefas & Conquistas/ })).toBeVisible();
    await expect(page.locator(".meta-empty").first()).toHaveAttribute("role", "status");
});

test("dashboard assistant uses the configured AI API", async ({ page }) => {
    await page.goto("/index.html");
    await page.locator("#login-email").fill(user.email);
    await page.locator("#login-password").fill("senha-segura-123");
    await page.getByRole("button", { name: "Entrar no Nexus Core" }).click();

    await expect(page).toHaveURL(/dashboard\.html$/);
    await page.locator("#assistantToggle").click();
    await page.locator("#assistantInput").fill("Analise minha semana");
    await page.locator("#assistantForm").evaluate((form) => form.requestSubmit());
    await expect(page.locator("#assistantMessages")).toContainText("Resposta da IA configurada pelo Nexus Core.");
});

test("music page reports Spotify OAuth configuration in the interface", async ({ page }) => {
    await page.goto("/index.html");
    await page.locator("#login-email").fill(user.email);
    await page.locator("#login-password").fill("senha-segura-123");
    await page.getByRole("button", { name: "Entrar no Nexus Core" }).click();
    await expect(page).toHaveURL(/dashboard\.html$/);
    await page.goto("/music.html?spotify_connected=1");
    await expect(page.locator("#musicConfigStatus")).toHaveText("Conta do Spotify vinculada com sucesso.");
});

test("command palette opens and navigates to a module", async ({ page }) => {
    await page.goto("/index.html");
    await page.locator("#login-email").fill(user.email);
    await page.locator("#login-password").fill("senha-segura-123");
    await page.getByRole("button", { name: "Entrar no Nexus Core" }).click();
    await expect(page).toHaveURL(/dashboard\.html$/);

    await page.locator("#commandPaletteTrigger").click();
    await expect(page.locator("#commandPalette")).toBeVisible();
    await page.locator("#commandPaletteInput").fill("second brain");
    await page.keyboard.press("Enter");
    await expect(page).toHaveURL(/app\.html\?app=second-brain$/);
});

test("timeline and health center modules render", async ({ page }) => {
    await page.goto("/index.html");
    await page.locator("#login-email").fill(user.email);
    await page.locator("#login-password").fill("senha-segura-123");
    await page.getByRole("button", { name: "Entrar no Nexus Core" }).click();
    await expect(page).toHaveURL(/dashboard\.html$/);

    await page.goto("/app.html?app=timeline");
    await expect(page.locator("#appTitle")).toHaveText("Timeline");
    await expect(page.locator("#timelineList")).toBeVisible();

    await page.goto("/app.html?app=health-center");
    await expect(page.locator("#appTitle")).toHaveText("Health Center");
    await expect(page.getByRole("button", { name: "Atualizar diagnóstico" })).toBeVisible();
});

test("life OS, Pomodoro and Second Brain modules render", async ({ page }) => {
    await page.goto("/index.html");
    await page.locator("#login-email").fill(user.email);
    await page.locator("#login-password").fill("senha-segura-123");
    await page.getByRole("button", { name: "Entrar no Nexus Core" }).click();
    await expect(page).toHaveURL(/dashboard\.html$/);

    await page.goto("/app.html?app=life-os");
    await expect(page.locator("#appTitle")).toHaveText("Life OS");

    await page.goto("/app.html?app=pomodoro");
    await expect(page.locator("#pomodoroValue")).toHaveText("25:00");

    await page.goto("/app.html?app=second-brain");
    await expect(page.locator("#brainPanelInsights")).toBeVisible();
});

test("dashboard summaries use account data instead of sample metrics", async ({ page }) => {
    await page.goto("/index.html");
    await page.locator("#login-email").fill(user.email);
    await page.locator("#login-password").fill("senha-segura-123");
    await page.getByRole("button", { name: "Entrar no Nexus Core" }).click();

    await expect(page).toHaveURL(/dashboard\.html$/);
    await expect(page.locator("#taskCountValue")).toHaveText("0");
    await expect(page.locator("#taskCountMeta")).toHaveText("0 pendentes");
    await expect(page.locator("#goalProgressValue")).toHaveText("0%");
    await expect(page.locator("#focusTimeValue")).toHaveText("0 min");
    await expect(page.locator("#focusSessionsValue")).toHaveText("0");
    await expect(page.locator("#recentActivityList .activity-empty")).toHaveText("Nenhuma atividade registrada ainda.");
    await expect(page.locator("#weeklyChart .widget-empty")).toHaveText("Sem atividades registradas neste período.");

    page.once("dialog", (dialog) => dialog.accept("Implementar widget real"));
    await page.locator("#todoAdd").click();
    await expect(page.locator("#taskCountValue")).toHaveText("1");
    await expect(page.locator("#taskCountMeta")).toHaveText("1 pendente");
    await expect(page.locator("#recentActivityList")).toContainText("Tarefa adicionada: Implementar widget real");
    await expect(page.locator("#weeklyChart .chart-bar")).toHaveCount(7);
    await page.getByRole("button", { name: "Ano" }).click();
    await expect(page.locator("#weeklyChart .chart-bar")).toHaveCount(12);
});

test("invalid login displays an inline error and stays on login", async ({ page }) => {
    await page.goto("/index.html");
    await page.locator("#login-email").fill(user.email);
    await page.locator("#login-password").fill("senha-incorreta");
    await page.getByRole("button", { name: "Entrar no Nexus Core" }).click();

    await expect(page.locator('[data-error="login-password"]'))
        .toHaveText("E-mail ou senha inválidos.");
    await expect(page).toHaveURL(/index\.html$/);
});

test("email MFA login waits for and submits the emailed code", async ({ page }) => {
    await page.goto("/index.html");
    await page.locator("#login-email").fill("mfa@example.com");
    await page.locator("#login-password").fill("senha-segura-123");
    await page.getByRole("button", { name: "Entrar no Nexus Core" }).click();

    await expect(page.locator("#loginMfaField")).toBeVisible();
    await expect(page.locator("#loginMfaHint")).toContainText("Enviamos um código");
    await page.locator("#login-mfa-code").fill("000000");
    await page.locator('#panel-login button[type="submit"]').click();
    await expect(page.locator('[data-error="login-mfa_code"]'))
        .toHaveText("Código de dois fatores inválido ou expirado.");
    await page.locator("#login-mfa-code").fill("123456");
    await page.locator('#panel-login button[type="submit"]').click();

    await expect(page).toHaveURL(/dashboard\.html$/);
});

test("password reset uses the form and validates matching passwords", async ({ page }) => {
    await page.goto("/index.html?password_reset=mock-reset-token");

    await expect(page.getByRole("heading", { name: "Redefinir senha" })).toBeVisible();
    await expect(page.locator("#panel-login")).toBeHidden();
    await page.locator("#reset-password").fill("senha-segura-123");
    await page.getByLabel("Confirmar nova senha").fill("senha-diferente");
    await page.getByRole("button", { name: "Redefinir senha" }).click();

    await expect(page.locator("#reset-password-confirm-error")).toHaveText("As senhas não coincidem.");
});

test("password recovery request has a visual form and generic confirmation", async ({ page }) => {
    await page.goto("/index.html");
    await page.locator("#login-email").fill(user.email);
    await page.getByRole("link", { name: "Esqueceu a senha?" }).click();

    await expect(page.getByRole("heading", { name: "Recuperar senha" })).toBeVisible();
    await expect(page.locator("#panel-login")).toBeHidden();
    await expect(page.locator("#reset-request-email")).toHaveValue(user.email);
    await page.getByRole("button", { name: "Enviar instruções" }).click();

    await expect(page.locator("#auth-status"))
        .toHaveText("Se o e-mail estiver cadastrado, enviaremos as instruções de recuperação.");
    await page.getByRole("button", { name: "Voltar ao login" }).click();
    await expect(page.locator("#panel-login")).toBeVisible();
});

test("password reset accepts a valid password and returns to login", async ({ page }) => {
    await page.goto("/index.html?password_reset=mock-reset-token");
    await page.locator("#reset-password").fill("Senha-segura-123");
    await page.locator("#reset-password-confirm").fill("Senha-segura-123");
    await page.getByRole("button", { name: "Redefinir senha" }).click();

    await expect(page.locator("#auth-status"))
        .toHaveText("Senha redefinida com sucesso. Faça login novamente.");
    await expect(page.locator("#panel-login")).toBeVisible();
});

test("local browser data is isolated by account ID", async ({ page }) => {
    await page.goto("/index.html");

    const values = await page.evaluate(() => {
        localStorage.setItem("nexus_token", "mock-access-token");
        localStorage.setItem("nexus_user_id", "7");
        window.NexusApi.localDataSet("nexus_fin_in", "100");
        const firstAccount = window.NexusApi.localDataGet("nexus_fin_in");

        localStorage.removeItem("nexus_token");
        const loggedOut = window.NexusApi.localDataGet("nexus_fin_in");

        localStorage.setItem("nexus_token", "mock-access-token");
        localStorage.setItem("nexus_user_id", "8");
        const secondAccount = window.NexusApi.localDataGet("nexus_fin_in");
        return { firstAccount, loggedOut, secondAccount };
    });

    expect(values).toEqual({ firstAccount: "100", loggedOut: null, secondAccount: null });
});

test("legacy browser data is moved only after explicit confirmation", async ({ page }) => {
    await page.goto("/index.html");
    await page.evaluate(() => {
        localStorage.setItem("nexus_cal_tasks", JSON.stringify([{ text: "Tarefa antiga" }]));
        localStorage.setItem("nexus_migration_complete:BlackCode:nexus_cal_tasks", "1");
    });
    page.once("dialog", (dialog) => dialog.accept());

    await page.locator("#login-email").fill(user.email);
    await page.locator("#login-password").fill("senha-segura-123");
    await page.getByRole("button", { name: "Entrar no Nexus Core" }).click();
    await expect(page).toHaveURL(/dashboard\.html$/);
    await expect(page.locator("#welcomeName")).toHaveText("Pessoa");

    const values = await page.evaluate(() => ({
        accountData: window.NexusApi.localDataGet("nexus_cal_tasks"),
        legacyData: localStorage.getItem("nexus_cal_tasks"),
        migrationStatus: window.NexusApi.localDataGet("nexus_migration_complete:7:nexus_cal_tasks")
    }));
    expect(values.accountData).toBe(JSON.stringify([{ text: "Tarefa antiga" }]));
    expect(values.legacyData).toBeNull();
    expect(values.migrationStatus).toBe("1");
});

test("declining legacy migration keeps data unassigned and preserved", async ({ page }) => {
    await page.goto("/index.html");
    await page.evaluate(() => {
        localStorage.setItem("nexus_cal_tasks", JSON.stringify([{ text: "Dado sem titular" }]));
    });
    page.once("dialog", (dialog) => dialog.dismiss());

    await page.locator("#login-email").fill(user.email);
    await page.locator("#login-password").fill("senha-segura-123");
    await page.getByRole("button", { name: "Entrar no Nexus Core" }).click();
    await expect(page.locator("#welcomeName")).toHaveText("Pessoa");

    const values = await page.evaluate(() => ({
        accountData: window.NexusApi.localDataGet("nexus_cal_tasks"),
        legacyData: localStorage.getItem("nexus_cal_tasks")
    }));
    expect(values.accountData).toBeNull();
    expect(values.legacyData).toBe(JSON.stringify([{ text: "Dado sem titular" }]));
});

test("project generator loads its account-scoped storage", async ({ page }) => {
    await page.goto("/index.html");
    await page.locator("#login-email").fill(user.email);
    await page.locator("#login-password").fill("senha-segura-123");
    await page.getByRole("button", { name: "Entrar no Nexus Core" }).click();
    await expect(page.locator("#welcomeName")).toHaveText("Pessoa");

    await page.goto("/app.html?app=project-generator");
    await expect(page.getByRole("heading", { name: "Tire sua ideia do papel" })).toBeVisible();
});

test("project generator creates a private GitHub repository for an account project", async ({ page }) => {
    await page.goto("/index.html");
    await page.locator("#login-email").fill(user.email);
    await page.locator("#login-password").fill("senha-segura-123");
    await page.getByRole("button", { name: "Entrar no Nexus Core" }).click();
    await expect(page.locator("#welcomeName")).toHaveText("Pessoa");

    await page.goto("/app.html?app=project-generator");
    await page.locator("#projectName").fill("Nexus Private Demo");
    await page.getByLabel("Criar repositório privado no GitHub").check();
    await page.getByRole("button", { name: "＋ Criar projeto e dashboard" }).click();
    await page.getByRole("button", { name: "Criar repositório privado no GitHub" }).click();

    await expect(page.getByRole("link", { name: "Abrir repositório ↗" }))
        .toHaveAttribute("href", "https://github.com/pessoa/Nexus-Private-Demo");
});

test("security settings identify sessions and revoke a selected device", async ({ page }) => {
    await page.goto("/index.html");
    await page.locator("#login-email").fill(user.email);
    await page.locator("#login-password").fill("senha-segura-123");
    await page.getByRole("button", { name: "Entrar no Nexus Core" }).click();
    await expect(page.locator("#welcomeName")).toHaveText("Pessoa");

    await page.goto("/app.html?app=seguranca");
    const sessions = page.locator("#sessionList article");
    await expect(sessions).toHaveCount(2);
    await expect(page.locator("#sessionList")).toContainText("Chrome · Windows · Esta sessão");
    await expect(page.locator("#sessionList")).toContainText("Firefox · Linux");

    await page.getByRole("button", { name: "Revogar sessão Firefox · Linux" }).click();

    await expect(sessions).toHaveCount(1);
    await expect(page.locator("#sessionList")).toContainText("Chrome · Windows · Esta sessão");
});

test("security settings enable email MFA after code confirmation", async ({ page }) => {
    await page.goto("/index.html");
    await page.locator("#login-email").fill(user.email);
    await page.locator("#login-password").fill("senha-segura-123");
    await page.getByRole("button", { name: "Entrar no Nexus Core" }).click();
    await expect(page.locator("#welcomeName")).toHaveText("Pessoa");

    await page.goto("/app.html?app=seguranca");
    await expect(page.locator("#emailMfaStatus")).toHaveText("Autenticação por e-mail desativada.");
    await page.getByRole("button", { name: "Ativar códigos por e-mail" }).click();
    await expect(page.locator("#emailMfaSetup")).toBeVisible();
    await page.locator("#emailMfaCode").fill("123456");
    await page.getByRole("button", { name: "Confirmar e-mail MFA" }).click();

    await expect(page.locator("#emailMfaStatus")).toHaveText("Autenticação por e-mail ativa.");
    await expect(page.locator("#recoveryCodesSection")).toBeVisible();
});
