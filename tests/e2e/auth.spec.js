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
