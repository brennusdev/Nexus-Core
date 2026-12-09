/* ==========================================================================
   NEXUS CORE — Lógica do Login/Cadastro
   ==========================================================================
   FASE 2:
   - Alternância de abas Entrar/Cadastrar
   - Validação dos formulários
   - Redirecionamento para dashboard.html após autenticação
   ========================================================================== */

(function () {
    "use strict";

    const tabs = document.querySelectorAll("[data-tab]");
    const forms = { login: null, register: null };
    const loader = document.getElementById("loader");
    const yearEl = document.getElementById("year");
    const authStatus = document.getElementById("auth-status");
    const authTabs = document.querySelector(".auth-tabs");
    const cardTitle = document.querySelector(".login-card__title");
    const cardSubtitle = document.querySelector(".login-card__subtitle");
    const defaultTitle = cardTitle ? cardTitle.textContent : "";
    const defaultSubtitle = cardSubtitle ? cardSubtitle.textContent : "";

    const oauthParams = new URLSearchParams(window.location.search);
    if (oauthParams.get("oauth_success") === "1") {
        const accessToken = oauthParams.get("oauth_access_token");
        const refreshToken = oauthParams.get("oauth_refresh_token");
        if (accessToken && refreshToken) {
            window.NexusApi.saveSocialSession(accessToken, refreshToken);
            window.location.replace("dashboard.html");
        } else {
            setAuthStatus("Falha ao concluir o login social.", false);
        }
    }

    function setAuthStatus(message, success) {
        if (!authStatus) return;
        authStatus.textContent = message;
        authStatus.classList.toggle("auth-status--success", Boolean(success));
        authStatus.hidden = !message;
    }

    document.querySelectorAll("[data-form]").forEach((form) => {
        forms[form.dataset.form] = form;
    });

    /* --- Abas --- */
    function activateTab(tabName) {
        tabs.forEach((tab) => {
            const isActive = tab.dataset.tab === tabName;
            tab.classList.toggle("auth-tabs__tab--active", isActive);
            tab.setAttribute("aria-selected", String(isActive));
        });
        Object.entries(forms).forEach(([name, form]) => {
            if (!form) return;
            form.hidden = name !== tabName;
        });
    }

    tabs.forEach((tab) => tab.addEventListener("click", () => activateTab(tab.dataset.tab)));

    const googleLoginBtn = document.getElementById("googleLoginBtn");
    if (googleLoginBtn) {
        googleLoginBtn.addEventListener("click", async () => {
            try {
                const result = await window.NexusApi.googleAuthorizeUrl();
                if (result.authorize_url) window.location.assign(result.authorize_url);
            } catch (error) {
                setAuthStatus(error.message, false);
            }
        });
    }

    const githubLoginBtn = document.getElementById("githubLoginBtn");
    if (githubLoginBtn) {
        githubLoginBtn.addEventListener("click", async () => {
            try {
                const result = await window.NexusApi.githubAuthorizeUrl();
                if (result.authorize_url) window.location.assign(result.authorize_url);
            } catch (error) {
                setAuthStatus(error.message, false);
            }
        });
    }

    /* --- Validação --- */
    function setError(form, fieldName, message) {
        const input = form.querySelector(`[name="${fieldName}"]`);
        const err = form.querySelector(`[data-error="${form.dataset.form}-${fieldName}"]`);
        if (err) err.textContent = message;
        if (input) input.style.borderColor = message ? "var(--color-error)" : "";
        return !message;
    }

    const emailRe = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

    function validateLogin(form) {
        const email = form.email.value.trim();
        const password = form.password.value;
        let ok = true;

        ok = setError(form, "email", !email
            ? "Informe seu e-mail." : !emailRe.test(email) ? "E-mail inválido." : "") && ok;

        ok = setError(form, "password", password.length < 6
            ? "A senha deve ter pelo menos 6 caracteres." : "") && ok;

        return ok;
    }

    function validateRegister(form) {
        const name = form.name.value.trim();
        const email = form.email.value.trim();
        const password = form.password.value;
        const confirm = form.confirm.value;
        let ok = true;

        ok = setError(form, "name", name.length < 3 ? "Informe seu nome completo." : "") && ok;
        ok = setError(form, "email", !email ? "Informe seu e-mail." : !emailRe.test(email) ? "E-mail inválido." : "") && ok;
        const passwordError = password.length < 12
            ? "A senha deve ter pelo menos 12 caracteres."
            : !/[A-Z]/.test(password)
                ? "A senha deve conter uma letra maiúscula."
                : !/[a-z]/.test(password)
                    ? "A senha deve conter uma letra minúscula."
                    : !/\d/.test(password)
                        ? "A senha deve conter um número."
                        : !/[!@#$%^&*(),.?":{}|<>_\-+=]/.test(password)
                            ? "A senha deve conter um caractere especial."
                            : "";
        ok = setError(form, "password", passwordError) && ok;
        ok = setError(form, "confirm", confirm !== password ? "As senhas não coincidem." : "") && ok;

        return ok;
    }

    const validators = { login: validateLogin, register: validateRegister };

    /* --- Submit + chamada real a API --- */
    Object.entries(forms).forEach(([name, form]) => {
        if (!form) return;

        form.addEventListener("submit", async (e) => {
            e.preventDefault();

            if (!validators[name](form)) return;

            // Mostra loader e trava o formulario
            loader.hidden = false;
            form.querySelectorAll("input, button").forEach((el) => (el.disabled = true));

            const isRegister = name === "register";
            const body = isRegister
                ? {
                    name: form.name.value.trim(),
                    email: form.email.value.trim(),
                    password: form.password.value
                }
                : {
                    email: form.email.value.trim(),
                    password: form.password.value
                };
            const mfaInput = form.querySelector('[name="mfa_code"]');
            const mfaCode = mfaInput ? mfaInput.value.trim() : "";
            if (!isRegister && mfaCode) {
                if (form.dataset.mfaMode === "email" && /^\d{6}$/.test(mfaCode)) {
                    body.email_code = mfaCode;
                } else if (/^\d{6}$/.test(mfaCode)) {
                    body.totp_code = mfaCode;
                } else {
                    body.recovery_code = mfaCode;
                }
            }

            try {
                if (isRegister) {
                    await window.NexusApi.register(body);
                    await window.NexusApi.login(
                        { email: body.email, password: body.password },
                        false
                    );
                } else {
                    const result = await window.NexusApi.login(body, Boolean(form.remember.checked));
                    if (result.mfa_required === "email") {
                        form.dataset.mfaMode = "email";
                        document.getElementById("loginMfaField").hidden = false;
                        document.getElementById("loginMfaHint").textContent =
                            `${result.message} Também é possível usar um código de recuperação.`;
                        mfaInput.focus();
                        return;
                    }
                }

                window.location.href = "dashboard.html";
            } catch (err) {
                if (err.status === 401) {
                    if (!isRegister && /dois fatores|código TOTP/i.test(err.message)) {
                        if (form.dataset.mfaMode !== "email") {
                            form.dataset.mfaMode = "factor";
                            document.getElementById("loginMfaField").hidden = false;
                            document.getElementById("loginMfaHint").textContent =
                                "Informe seu código TOTP ou um código de recuperação.";
                        }
                        setError(form, "mfa_code", err.message);
                    } else {
                        setError(form, "password", err.message);
                    }
                } else if (err.status === 409) {
                    setError(form, "email", err.message);
                } else if (err.status === 422) {
                    setError(form, !isRegister && mfaCode ? "mfa_code" : isRegister ? "email" : "password", err.message);
                } else if (err.status === 429 || err.status === 503) {
                    setError(form, mfaCode ? "mfa_code" : "email", err.message);
                } else {
                    console.error("Falha na autenticação com a API.", err);
                    setError(form, mfaCode ? "mfa_code" : "email",
                        err.message || "Não foi possível conectar ao serviço de autenticação. Tente novamente.");
                }
            } finally {
                loader.hidden = true;
                form.querySelectorAll("input, button").forEach((el) => (el.disabled = false));
            }
        });

        form.addEventListener("input", (e) => setError(form, e.target.name, ""));
    });

    const forgotPasswordLink = document.getElementById("forgotPasswordLink");
    const passwordResetRequestForm = document.getElementById("password-reset-request-form");
    const forgotCancel = document.getElementById("forgot-cancel");

    function showLoginForm() {
        if (passwordResetRequestForm) passwordResetRequestForm.hidden = true;
        if (passwordResetForm) passwordResetForm.hidden = true;
        if (authTabs) authTabs.hidden = false;
        if (cardTitle) cardTitle.textContent = defaultTitle;
        if (cardSubtitle) cardSubtitle.textContent = defaultSubtitle;
        setAuthStatus("", false);
        activateTab("login");
    }

    if (forgotPasswordLink) {
        forgotPasswordLink.addEventListener("click", (event) => {
            event.preventDefault();
            const loginEmail = document.getElementById("login-email");
            const requestEmail = document.getElementById("reset-request-email");
            if (requestEmail && loginEmail) requestEmail.value = loginEmail.value.trim();
            if (authTabs) authTabs.hidden = true;
            Object.values(forms).forEach((form) => { if (form) form.hidden = true; });
            if (passwordResetRequestForm) passwordResetRequestForm.hidden = false;
            if (cardTitle) cardTitle.textContent = "Recuperar senha";
            if (cardSubtitle) cardSubtitle.textContent = "Enviaremos um link para o e-mail da sua conta.";
            setAuthStatus("", false);
            if (requestEmail) requestEmail.focus();
        });
    }

    if (passwordResetRequestForm) {
        passwordResetRequestForm.addEventListener("submit", async (event) => {
            event.preventDefault();
            const emailInput = document.getElementById("reset-request-email");
            const emailError = document.getElementById("reset-request-email-error");
            const email = emailInput.value.trim();
            emailError.textContent = emailRe.test(email) ? "" : "Informe um e-mail válido.";
            if (emailError.textContent) return;

            loader.hidden = false;
            passwordResetRequestForm.querySelectorAll("input, button").forEach((element) => {
                element.disabled = true;
            });
            try {
                await window.NexusApi.requestPasswordReset(email);
                setAuthStatus("Se o e-mail estiver cadastrado, enviaremos as instruções de recuperação.", true);
            } catch (error) {
                console.error("Falha ao solicitar recuperação de senha.", error);
                setAuthStatus("Não foi possível solicitar a recuperação agora. Tente novamente.", false);
            } finally {
                loader.hidden = true;
                passwordResetRequestForm.querySelectorAll("input, button").forEach((element) => {
                    element.disabled = false;
                });
            }
        });

        passwordResetRequestForm.addEventListener("input", () => {
            const emailError = document.getElementById("reset-request-email-error");
            if (emailError) emailError.textContent = "";
        });
    }

    if (forgotCancel) forgotCancel.addEventListener("click", showLoginForm);

    const actionParams = new URLSearchParams(window.location.search);
    const passwordReset = actionParams.get("password_reset");
    const passwordResetForm = document.getElementById("password-reset-form");
    const resetCancel = document.getElementById("reset-cancel");

    function clearPasswordResetParam() {
        const url = new URL(window.location.href);
        url.searchParams.delete("password_reset");
        window.history.replaceState(null, "", url);
    }

    function returnToLogin() {
        showLoginForm();
        clearPasswordResetParam();
    }

    if (passwordReset && passwordResetForm) {
        if (authTabs) authTabs.hidden = true;
        Object.values(forms).forEach((form) => {
            if (form) form.hidden = true;
        });
        passwordResetForm.hidden = false;
        if (cardTitle) cardTitle.textContent = "Redefinir senha";
        if (cardSubtitle) cardSubtitle.textContent = "Escolha uma nova senha para sua conta.";

        passwordResetForm.addEventListener("submit", async (event) => {
            event.preventDefault();
            const passwordInput = document.getElementById("reset-password");
            const confirmInput = document.getElementById("reset-password-confirm");
            const passwordError = document.getElementById("reset-password-error");
            const confirmError = document.getElementById("reset-password-confirm-error");
            const newPassword = passwordInput.value;
            const confirmation = confirmInput.value;
            passwordError.textContent = newPassword.length < 12
                ? "A senha deve ter pelo menos 12 caracteres."
                : !/[A-Z]/.test(newPassword)
                    ? "A senha deve conter uma letra maiúscula."
                    : !/[a-z]/.test(newPassword)
                        ? "A senha deve conter uma letra minúscula."
                        : !/\d/.test(newPassword)
                            ? "A senha deve conter um número."
                            : !/[!@#$%^&*(),.?":{}|<>_\-+=]/.test(newPassword)
                                ? "A senha deve conter um caractere especial."
                                : "";
            confirmError.textContent = confirmation !== newPassword
                ? "As senhas não coincidem."
                : "";
            if (passwordError.textContent || confirmError.textContent) return;

            setAuthStatus("", false);
            loader.hidden = false;
            passwordResetForm.querySelectorAll("input, button").forEach((element) => {
                element.disabled = true;
            });
            try {
                await window.NexusApi.confirmPasswordReset(passwordReset, newPassword);
                passwordInput.value = "";
                confirmInput.value = "";
                passwordResetForm.hidden = true;
                if (authTabs) authTabs.hidden = false;
                activateTab("login");
                if (cardTitle) cardTitle.textContent = "Senha atualizada";
                if (cardSubtitle) cardSubtitle.textContent = "Entre usando sua nova senha.";
                setAuthStatus("Senha redefinida com sucesso. Faça login novamente.", true);
                clearPasswordResetParam();
            } catch (error) {
                setAuthStatus(error.message || "Não foi possível redefinir a senha. Solicite um novo link.", false);
            } finally {
                loader.hidden = true;
                passwordResetForm.querySelectorAll("input, button").forEach((element) => {
                    element.disabled = false;
                });
            }
        });

        passwordResetForm.addEventListener("input", (event) => {
            const errorId = event.target.name === "new_password"
                ? "reset-password-error"
                : "reset-password-confirm-error";
            const error = document.getElementById(errorId);
            if (error) error.textContent = "";
        });
    }

    if (resetCancel) resetCancel.addEventListener("click", returnToLogin);

    const emailConfirmation = actionParams.get("email_confirmation");
    if (emailConfirmation) {
        window.NexusApi.confirmEmail(emailConfirmation)
            .then(() => setAuthStatus("E-mail confirmado com sucesso.", true))
            .catch((error) => setAuthStatus(`Não foi possível confirmar o e-mail: ${error.message}`, false));
    }
/* --- Tema (4 fundos: claro, escuro, clássico, cyberpunk) --- */
    const themeToggle = document.getElementById("themeToggle");

    // Mesma ordem e rótulos do dashboard
    const THEME_ORDER = ["light", "dark", "classico", "cyberpunk"];
    const THEME_META = {
        light:     { icon: "☀️", label: "Claro" },
        dark:      { icon: "🌙", label: "Escuro" },
        classico:  { icon: "🏛️", label: "Clássico" },
        cyberpunk: { icon: "🌆", label: "Cyberpunk" }
    };

    function normalizeTheme(theme) {
        if (theme === "minimalista") return "light";
        return THEME_META[theme] ? theme : "light";
    }

    function applyTheme(theme) {
        theme = normalizeTheme(theme);
        document.documentElement.setAttribute("data-theme", theme);
        window.NexusApi.localDataSet("nexus_theme", theme);
        if (themeToggle) {
            const idx = THEME_ORDER.indexOf(theme);
            const next = THEME_ORDER[(idx + 1) % THEME_ORDER.length];
            const meta = THEME_META[next];
            themeToggle.textContent = meta ? meta.icon : "🎨";
            themeToggle.title = `Tema: ${(THEME_META[theme] || { label: theme }).label} · Próximo: ${meta ? meta.label : ""}`;
        }
    }

    // Aplica tema salvo ao carregar
    applyTheme(window.NexusApi.localDataGet("nexus_theme") || "light");

    if (themeToggle) {
        themeToggle.addEventListener("click", () => {
            const current = document.documentElement.getAttribute("data-theme");
            const idx = THEME_ORDER.indexOf(current);
            const next = THEME_ORDER[(idx + 1) % THEME_ORDER.length] || "light";
            applyTheme(next);
        });
    }

    /* --- Init --- */
    if (yearEl) yearEl.textContent = new Date().getFullYear();
    const active = document.querySelector(".auth-tabs__tab--active");
    if (active && !passwordReset) activateTab(active.dataset.tab);
})();
