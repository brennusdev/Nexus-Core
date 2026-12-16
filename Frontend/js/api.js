(function () {
    "use strict";

    class ApiError extends Error {
        constructor(message, status, detail) {
            super(message);
            this.name = "ApiError";
            this.status = status;
            this.detail = detail;
        }
    }

    const apiBase = (window.NEXUS_API_URL || "").replace(/\/+$/, "");
    let syncStatusElement = null;
    const LEGACY_RESOURCES = new Set(["tasks", "goals", "notes", "projects"]);
    const LEGACY_STORAGE_EXCLUSIONS = new Set([
        "nexus_token",
        "nexus_refresh_token",
        "nexus_user",
        "nexus_user_id"
    ]);

    function getAccountStorageKey(key, userId) {
        const activeUserId = getToken()
            ? localStorage.getItem("nexus_user_id") || sessionStorage.getItem("nexus_user_id")
            : null;
        const accountId = userId !== undefined && userId !== null ? userId : activeUserId || "guest";
        return `nexus_account:${encodeURIComponent(String(accountId))}:${key}`;
    }

    function localDataGet(key) {
        return localStorage.getItem(getAccountStorageKey(key));
    }

    function localDataSet(key, value) {
        localStorage.setItem(getAccountStorageKey(key), String(value));
    }

    function localDataRemove(key) {
        localStorage.removeItem(getAccountStorageKey(key));
    }

    function migrateLegacyLocalStorage(user) {
        if (!user || user.id === undefined || user.id === null) return;
        const userKey = encodeURIComponent(String(user.id));
        const migrationKey = `nexus_legacy_migration:${userKey}`;
        if (localStorage.getItem(migrationKey)) return;

        const legacyKeys = Array.from({ length: localStorage.length }, (_, index) => localStorage.key(index))
            .filter((key) =>
                key &&
                key.startsWith("nexus_") &&
                !LEGACY_STORAGE_EXCLUSIONS.has(key) &&
                !key.startsWith("nexus_account:") &&
                !key.startsWith("nexus_legacy_migration:")
            );
        if (!legacyKeys.length) {
            return;
        }

        const approved = window.confirm(
            `Encontramos ${legacyKeys.length} item(ns) locais deste navegador sem vínculo confiável com uma conta. ` +
            `Deseja movê-los para a conta ${user.email || user.name || userKey}? ` +
            "Isso não envia dados ao servidor; cada sincronização continuará pedindo confirmação. " +
            "Se recusar, os dados antigos ficam preservados sem associação."
        );
        if (!approved) return;

        const copied = [];
        try {
            legacyKeys.forEach((key) => {
                const identityScopedKey = key.match(/^(nexus_(?:migration_complete|migration_batch|backup):)[^:]+:(.+)$/);
                let storageKey = identityScopedKey
                    ? `${identityScopedKey[1]}${userKey}:${identityScopedKey[2]}`
                    : key;
                if (storageKey.startsWith("nexus_project_generator_v1:")) {
                    storageKey = `nexus_project_generator_v1:${userKey}`;
                }
                const scopedKey = getAccountStorageKey(storageKey, user.id);
                if (localStorage.getItem(scopedKey) !== null) return;
                localStorage.setItem(scopedKey, localStorage.getItem(key));
                copied.push({ key, scopedKey });
            });
            localStorage.setItem(migrationKey, "imported");
        } catch (error) {
            copied.forEach(({ scopedKey }) => localStorage.removeItem(scopedKey));
            console.error("Não foi possível isolar os dados locais antigos.", error);
            window.alert(
                "O login foi concluído, mas os dados locais antigos não puderam ser movidos. " +
                "Eles foram mantidos sem associação; libere espaço no navegador e tente novamente."
            );
            return;
        }

        copied.forEach(({ key }) => localStorage.removeItem(key));
    }

    function getToken() {
        return localStorage.getItem("nexus_token") || sessionStorage.getItem("nexus_token");
    }

    function getRefreshToken() {
        return localStorage.getItem("nexus_refresh_token") || sessionStorage.getItem("nexus_refresh_token");
    }

    function clearSession() {
        localStorage.removeItem("nexus_token");
        localStorage.removeItem("nexus_refresh_token");
        localStorage.removeItem("nexus_user");
        localStorage.removeItem("nexus_user_id");
        sessionStorage.removeItem("nexus_token");
        sessionStorage.removeItem("nexus_refresh_token");
        sessionStorage.removeItem("nexus_user");
        sessionStorage.removeItem("nexus_user_id");
    }

    function setUser(user, importLegacy = false) {
        if (importLegacy) migrateLegacyLocalStorage(user);
        localStorage.setItem("nexus_user", user.name);
        localStorage.setItem("nexus_user_id", String(user.id));
        window.dispatchEvent(new CustomEvent("nexus:authenticated", { detail: user }));
    }

    function saveSession(data, remember, importLegacy = false) {
        clearSession();
        const storage = remember ? localStorage : sessionStorage;
        storage.setItem("nexus_token", data.access_token);
        storage.setItem("nexus_refresh_token", data.refresh_token);
        storage.setItem("nexus_user", data.user.name);
        setUser(data.user, importLegacy);
    }

    let refreshInFlight = null;

    function refreshSession() {
        if (!refreshInFlight) {
            refreshInFlight = (async () => {
                const refreshToken = getRefreshToken();
                if (!refreshToken) {
                    throw new ApiError("Sessão expirada. Entre novamente.", 401);
                }
                const response = await fetch(`${apiBase}/auth/refresh`, {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ refresh_token: refreshToken })
                });
                const raw = await response.text();
                const data = raw ? (() => { try { return JSON.parse(raw); } catch (error) { return null; } })() : null;
                if (!response.ok) {
                    const detail = data && data.detail;
                    const message = typeof detail === "string"
                        ? detail
                        : "Não foi possível renovar a sessão.";
                    if (response.status === 401) clearSession();
                    throw new ApiError(message, response.status, detail);
                }

                const remember = Boolean(
                    localStorage.getItem("nexus_token") ||
                    localStorage.getItem("nexus_refresh_token")
                );
                saveSession(data, remember);
                return data.access_token;
            })().finally(() => {
                refreshInFlight = null;
            });
        }
        return refreshInFlight;
    }

    async function request(path, options) {
        if (!apiBase) {
            throw new Error("A URL da API não está configurada.");
        }

        const { auth, ...fetchOptions } = options || {};
        const headers = new Headers(fetchOptions.headers || {});
        if (fetchOptions.body && !headers.has("Content-Type")) {
            headers.set("Content-Type", "application/json");
        }

        const send = (token) => {
            const requestHeaders = new Headers(headers);
            if (token && auth !== false) {
                requestHeaders.set("Authorization", `Bearer ${token}`);
            } else {
                requestHeaders.delete("Authorization");
            }
            return fetch(`${apiBase}${path}`, { ...fetchOptions, headers: requestHeaders });
        };

        let response = await send(getToken());
        if (
            response.status === 401 &&
            auth !== false &&
            path !== "/auth/refresh" &&
            getRefreshToken()
        ) {
            const refreshedToken = await refreshSession();
            response = await send(refreshedToken);
        }
        const raw = await response.text();
        const data = raw ? (() => { try { return JSON.parse(raw); } catch (error) { return null; } })() : null;

        if (!response.ok) {
            const detail = data && data.detail;
            const message = typeof detail === "string"
                ? detail
                : "Não foi possível concluir a solicitação. Verifique os dados e tente novamente.";
            throw new ApiError(message, response.status, detail);
        }

        return data;
    }

    async function login(credentials, remember) {
        const data = await request("/auth/login", {
            method: "POST",
            auth: false,
            body: JSON.stringify(credentials)
        });
        if (data.access_token && data.refresh_token) {
            saveSession(data, remember, true);
        }
        return data;
    }

    async function register(user) {
        return request("/auth/register", {
            method: "POST",
            auth: false,
            body: JSON.stringify(user)
        });
    }

    async function googleAuthorizeUrl() {
        return request("/auth/social/google/authorize", { auth: false });
    }

    async function githubAuthorizeUrl() {
        return request("/auth/social/github/authorize", { auth: false });
    }

    function saveSocialSession(accessToken, refreshToken) {
        saveSession({
            access_token: accessToken,
            refresh_token: refreshToken,
            token_type: "bearer"
        }, true, true);
    }

    async function adminUsers() {
        return request("/auth/admin/users");
    }

    async function adminAudit() {
        return request("/auth/admin/audit");
    }

    async function adminUnlockUser(userId) {
        return request(`/auth/admin/users/${encodeURIComponent(userId)}/unlock`, { method: "POST" });
    }

    async function adminRevokeUserSessions(userId) {
        return request(`/auth/admin/users/${encodeURIComponent(userId)}/revoke-sessions`, { method: "POST" });
    }

    async function currentUser() {
        const user = await request("/auth/me");
        setUser(user);
        return user;
    }

    async function updateProfile(payload) {
        const user = await request("/auth/me", {
            method: "PATCH",
            body: JSON.stringify(payload)
        });
        setUser(user);
        return user;
    }

    async function changePassword(payload) {
        return request("/auth/password/change", {
            method: "POST",
            body: JSON.stringify(payload)
        });
    }

    async function listSessions() {
        return request("/auth/sessions");
    }

    async function revokeSession(sessionId) {
        return request(`/auth/sessions/${encodeURIComponent(sessionId)}`, { method: "DELETE" });
    }

    async function revokeAllSessions() {
        return request("/auth/sessions/revoke-all", { method: "POST" });
    }

    async function setupTotp() {
        return request("/auth/2fa/setup", { method: "POST" });
    }

    async function enableTotp(code) {
        return request("/auth/2fa/enable", {
            method: "POST",
            body: JSON.stringify({ code })
        });
    }

    async function disableTotp(code) {
        return request("/auth/2fa/disable", {
            method: "POST",
            body: JSON.stringify({ code })
        });
    }

    async function requestEmailMfaCode() {
        return request("/auth/2fa/email/enable/request", { method: "POST" });
    }

    async function enableEmailMfa(code) {
        return request("/auth/2fa/email/enable/confirm", {
            method: "POST",
            body: JSON.stringify({ code })
        });
    }

    async function disableEmailMfa(payload) {
        return request("/auth/2fa/email/disable", {
            method: "POST",
            body: JSON.stringify(payload)
        });
    }

    async function generateRecoveryCodes(currentPassword) {
        return request("/auth/2fa/recovery-codes", {
            method: "POST",
            body: JSON.stringify({ current_password: currentPassword })
        });
    }

    async function deleteAccount(password) {
        return request("/auth/account", {
            method: "DELETE",
            body: JSON.stringify({ password })
        });
    }

    async function requestAccountDeletion(password) {
        return request("/auth/account/delete/request", {
            method: "POST",
            body: JSON.stringify({ password })
        });
    }

    async function cancelAccountDeletion(token) {
        return request("/auth/account/delete/cancel", {
            method: "POST",
            auth: false,
            body: JSON.stringify({ token })
        });
    }

    async function musicConfig() {
        return request("/integrations/music/config");
    }

    async function musicAuthorize() {
        return request("/integrations/music/authorize");
    }

    async function disconnectMusic() {
        return request("/integrations/music", { method: "DELETE" });
    }

    async function analyticsSummary() {
        return request("/analytics/summary");
    }

    async function databaseQuery(sql) {
        return request("/database/query", {
            method: "POST",
            body: JSON.stringify({ sql })
        });
    }

    async function listFiles(path) {
        return request(`/files?path=${encodeURIComponent(path || "")}`);
    }

    async function readFile(path) {
        return request("/files/read", {
            method: "POST",
            body: JSON.stringify({ path })
        });
    }

    async function writeFile(path, content) {
        return request("/files/write", {
            method: "PUT",
            body: JSON.stringify({ path, content })
        });
    }

    async function deleteFile(path) {
        return request("/files", {
            method: "DELETE",
            body: JSON.stringify({ path })
        });
    }

    async function backupExport() {
        return request("/backup/export");
    }

    async function backupRestore(payload) {
        return request("/backup/restore", {
            method: "POST",
            body: JSON.stringify(payload)
        });
    }

    async function notificationsList() {
        return request("/notifications");
    }

    async function createNotification(payload) {
        return request("/notifications", {
            method: "POST",
            body: JSON.stringify(payload)
        });
    }

    async function requestPasswordReset(email) {
        return request("/auth/password/reset/request", {
            method: "POST",
            auth: false,
            body: JSON.stringify({ email })
        });
    }

    async function confirmPasswordReset(token, newPassword) {
        return request("/auth/password/reset/confirm", {
            method: "POST",
            auth: false,
            body: JSON.stringify({ token, new_password: newPassword })
        });
    }

    async function confirmEmail(token) {
        return request("/auth/email/confirm", {
            method: "POST",
            auth: false,
            body: JSON.stringify({ token })
        });
    }

    async function githubConfig() {
        return request("/integrations/github/config");
    }

    async function githubIntegrationStatus() {
        return request("/integrations/github/status");
    }

    async function githubIntegrationAuthorizeUrl() {
        return request("/integrations/github/authorize");
    }

    async function createGitHubRepository(payload) {
        return request("/integrations/github/repositories", {
            method: "POST",
            body: JSON.stringify(payload)
        });
    }

    async function redisHealth() {
        return request("/integrations/redis/health");
    }

    async function aiChat(message) {
        return request("/ai/chat", {
            method: "POST",
            body: JSON.stringify({ message })
        });
    }

    async function healthStatus() {
        return request("/health");
    }

    async function versionInfo() {
        return request("/version");
    }

    async function resourceList(resource) {
        return request(`/${resource}`);
    }

    async function resourceCreate(resource, payload) {
        return request(`/${resource}`, {
            method: "POST",
            body: JSON.stringify(payload)
        });
    }

    async function resourceUpdate(resource, id, payload) {
        return request(`/${resource}/${encodeURIComponent(id)}`, {
            method: "PATCH",
            body: JSON.stringify(payload)
        });
    }

    async function resourceDelete(resource, id) {
        return request(`/${resource}/${encodeURIComponent(id)}`, { method: "DELETE" });
    }

    async function resourceImport(resource, clientId, records) {
        if (!LEGACY_RESOURCES.has(resource)) {
            throw new Error("Tipo de dado legado não suportado.");
        }
        return request(`/migration/${resource}`, {
            method: "POST",
            body: JSON.stringify({ client_id: clientId, records })
        });
    }

    function reportSyncStatus(message, isError) {
        if (!document.body) return;
        if (!syncStatusElement) {
            syncStatusElement = document.createElement("div");
            syncStatusElement.setAttribute("role", "status");
            syncStatusElement.setAttribute("aria-live", "polite");
            Object.assign(syncStatusElement.style, {
                position: "fixed",
                top: "12px",
                left: "50%",
                transform: "translateX(-50%)",
                zIndex: "99999",
                maxWidth: "min(92vw, 720px)",
                padding: "12px 18px",
                borderRadius: "8px",
                color: "#fff",
                fontSize: "14px",
                boxShadow: "0 4px 18px rgba(0,0,0,.2)"
            });
            document.body.appendChild(syncStatusElement);
        }
        syncStatusElement.style.background = isError ? "#9b2c2c" : "#236b4a";
        syncStatusElement.textContent = message;
        syncStatusElement.hidden = !message;
    }

    function clearSyncStatus() {
        if (syncStatusElement) syncStatusElement.hidden = true;
    }

    function preserveLocalBackup(storageKey) {
        const data = localDataGet(storageKey);
        if (!data) return;
        const userKey = encodeURIComponent(localStorage.getItem("nexus_user_id") || "unknown");
        const backupKey = `nexus_backup:${userKey}:${storageKey}`;
        if (!localDataGet(backupKey)) {
            localDataSet(backupKey, data);
        }
    }

    function reportLocalOnly(storageKey, message) {
        preserveLocalBackup(storageKey);
        reportSyncStatus(message, true);
    }

    function createUuid() {
        if (window.crypto && typeof window.crypto.randomUUID === "function") {
            return window.crypto.randomUUID();
        }
        return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, (character) => {
            const random = Math.random() * 16 | 0;
            return (character === "x" ? random : (random & 3 | 8)).toString(16);
        });
    }

    async function migrateLegacy(resource, storageKey, records) {
        if (!getToken() || !Array.isArray(records) || records.length === 0) return true;
        const userKey = encodeURIComponent(localStorage.getItem("nexus_user_id") || "unknown");
        const completeKey = `nexus_migration_complete:${userKey}:${storageKey}`;
        if (localDataGet(completeKey) === "1") return true;

        const approved = window.confirm(
            `Encontramos ${records.length} registro(s) salvo(s) neste navegador em "${storageKey}". ` +
            "Deseja importá-los para sua conta? Os dados locais serão mantidos como backup. " +
            "Se já houver cópias na conta, a importação poderá criar duplicatas."
        );
        if (!approved) {
            reportSyncStatus(
                "Importação cancelada. Os dados continuam apenas neste navegador e ainda não estão sincronizados.",
                true
            );
            return false;
        }

        const clientIdKey = `nexus_migration_batch:${userKey}:${storageKey}`;
        let clientId = localDataGet(clientIdKey);
        if (!clientId) {
            clientId = createUuid();
            localDataSet(clientIdKey, clientId);
        }

        try {
            const result = await resourceImport(resource, clientId, records);
            localDataSet(completeKey, "1");
            reportSyncStatus(
                result.imported
                    ? `${result.count} registro(s) importado(s). O backup local foi mantido.`
                    : "Esta importação já havia sido concluída. O backup local foi mantido.",
                false
            );
            return true;
        } catch (error) {
            reportSyncStatus(
                `Não foi possível importar os dados de "${storageKey}". O backup local foi mantido. ${error.message}`,
                true
            );
            return false;
        }
    }

    async function requireAuth() {
        if (!getToken()) {
            window.location.replace("index.html");
            return;
        }

        try {
            await currentUser();
            document.documentElement.classList.remove("auth-pending");
        } catch (error) {
            if (error.status === 401) {
                clearSession();
                window.location.replace("index.html");
                return;
            }

            const destination = new URL("index.html", window.location.href);
            destination.searchParams.set("auth_error", "unavailable");
            window.location.replace(destination.href);
        }
    }

    window.NexusApi = {
        ApiError,
        clearSession,
        localDataGet,
        localDataSet,
        localDataRemove,
        getRefreshToken,
        currentUser,
        updateProfile,
        changePassword,
        listSessions,
        revokeSession,
        revokeAllSessions,
        setupTotp,
        enableTotp,
        disableTotp,
        requestEmailMfaCode,
        enableEmailMfa,
        disableEmailMfa,
        generateRecoveryCodes,
        deleteAccount,
        requestAccountDeletion,
        cancelAccountDeletion,
        musicConfig,
        musicAuthorize,
        disconnectMusic,
        analyticsSummary,
        databaseQuery,
        listFiles,
        readFile,
        writeFile,
        deleteFile,
        backupExport,
        backupRestore,
        notificationsList,
        createNotification,
        requestPasswordReset,
        confirmPasswordReset,
        confirmEmail,
        githubConfig,
        githubIntegrationStatus,
        githubIntegrationAuthorizeUrl,
        createGitHubRepository,
        aiChat,
        redisHealth,
        healthStatus,
        versionInfo,
        getToken,
        login,
        register,
        googleAuthorizeUrl,
        githubAuthorizeUrl,
        saveSocialSession,
        adminUsers,
        adminAudit,
        adminUnlockUser,
        adminRevokeUserSessions,
        resourceList,
        resourceCreate,
        resourceUpdate,
        resourceDelete,
        resourceImport,
        migrateLegacy,
        preserveLocalBackup,
        reportLocalOnly,
        reportSyncStatus,
        clearSyncStatus,
        requireAuth
    };
})();
