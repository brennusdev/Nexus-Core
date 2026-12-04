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

    function getToken() {
        return localStorage.getItem("nexus_token") || sessionStorage.getItem("nexus_token");
    }

    function clearSession() {
        localStorage.removeItem("nexus_token");
        localStorage.removeItem("nexus_user");
        sessionStorage.removeItem("nexus_token");
        sessionStorage.removeItem("nexus_user");
    }

    function setUser(user) {
        localStorage.setItem("nexus_user", user.name);
        window.dispatchEvent(new CustomEvent("nexus:authenticated", { detail: user }));
    }

    function saveSession(data, remember) {
        clearSession();
        const storage = remember ? localStorage : sessionStorage;
        storage.setItem("nexus_token", data.access_token);
        storage.setItem("nexus_user", data.user.name);
        setUser(data.user);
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

        const token = getToken();
        if (token && auth !== false) {
            headers.set("Authorization", `Bearer ${token}`);
        }

        const response = await fetch(`${apiBase}${path}`, {
            ...fetchOptions,
            headers
        });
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
        saveSession(data, remember);
        return data;
    }

    async function register(user) {
        return request("/auth/register", {
            method: "POST",
            auth: false,
            body: JSON.stringify(user)
        });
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

    async function deleteAccount(password) {
        return request("/auth/account", {
            method: "DELETE",
            body: JSON.stringify({ password })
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

    async function redisHealth() {
        return request("/integrations/redis/health");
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
        const data = localStorage.getItem(storageKey);
        if (!data) return;
        const userKey = encodeURIComponent(localStorage.getItem("nexus_user") || "unknown");
        const backupKey = `nexus_backup:${userKey}:${storageKey}`;
        if (!localStorage.getItem(backupKey)) {
            localStorage.setItem(backupKey, data);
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
        const userKey = encodeURIComponent(localStorage.getItem("nexus_user") || "unknown");
        const completeKey = `nexus_migration_complete:${userKey}:${storageKey}`;
        if (localStorage.getItem(completeKey) === "1") return true;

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
        let clientId = localStorage.getItem(clientIdKey);
        if (!clientId) {
            clientId = createUuid();
            localStorage.setItem(clientIdKey, clientId);
        }

        try {
            const result = await resourceImport(resource, clientId, records);
            localStorage.setItem(completeKey, "1");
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
        currentUser,
        updateProfile,
        changePassword,
        listSessions,
        revokeSession,
        revokeAllSessions,
        setupTotp,
        enableTotp,
        disableTotp,
        deleteAccount,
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
        redisHealth,
        getToken,
        login,
        register,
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
