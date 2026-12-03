/* ==========================================================================
   NEXUS CORE — Dashboard Logic
   ==========================================================================
   Funcionalidades:
   1. Sidebar (toggle + logout)
   2. Tema escuro/claro (toggle)
   3. Relógio ao vivo
   4. Calendário interativo + adicionar tarefas do dia
   5. Widgets rápidos (navegação via app.html)
   6. Gráfico de Progresso Semanal
   7. Tarefa do dia (adicionar)
   ========================================================================== */

(function () {
    "use strict";

    (function bootTheme() {
        let theme = localStorage.getItem("nexus_theme") || "light";
        if (theme === "minimalista") theme = "light";
        if (!["light", "dark", "classico", "cyberpunk"].includes(theme)) theme = "light";
        document.documentElement.setAttribute("data-theme", theme);
    })();

    /* ============================================================
       1. SIDEBAR + USUÁRIO
       ============================================================ */
    const sidebar = document.getElementById("sidebar");
    const toggle = document.getElementById("sidebarToggle");
    const logoutBtn = document.getElementById("logoutBtn");

    const userName = localStorage.getItem("nexus_user") || "BlackCode";
    const init = (userName || "B").charAt(0).toUpperCase();

    const userNameEl = document.getElementById("userName");
    const welcomeName = document.getElementById("welcomeName");
    const userAvatar = document.getElementById("userAvatar");
    const avatarTop = document.getElementById("avatarTop");

    if (userNameEl) userNameEl.textContent = userName;
    if (welcomeName) welcomeName.textContent = userName.split(" ")[0];
    if (userAvatar) userAvatar.textContent = init;
    if (avatarTop) avatarTop.textContent = init;

    if (toggle) toggle.addEventListener("click", () => sidebar.classList.toggle("sidebar--open"));
    if (logoutBtn) logoutBtn.addEventListener("click", () => {
        window.NexusApi.clearSession();
        window.location.href = "index.html";
    });

/* ============================================================
       2. TEMA — 4 fundos (claro, escuro, clássico, cyberpunk)
       ============================================================ */
    const themeToggle = document.getElementById("themeToggle");
    const themePicker = document.querySelector(".theme-picker");
    const themeMenu = document.getElementById("themeMenu");
    const themeOptions = document.querySelectorAll(".theme-opt");

    const assistantToggle = document.getElementById("assistantToggle");
    const assistantPanel = document.getElementById("assistantPanel");
    const assistantClose = document.getElementById("assistantClose");
    const assistantMessages = document.getElementById("assistantMessages");
    const assistantForm = document.getElementById("assistantForm");
    const assistantInput = document.getElementById("assistantInput");
    const assistantChips = document.querySelectorAll(".assistant-chip");

    const ASSISTANT_STORAGE_KEY = "nexus_assistant_messages";
    const ASSISTANT_OPEN_KEY = "nexus_assistant_open";

    let assistantConversation = JSON.parse(localStorage.getItem(ASSISTANT_STORAGE_KEY) || "[]");
    if (!assistantConversation.length) {
        assistantConversation = [
            { role: "bot", text: "Olá! Eu sou o Assistente Nexus. Posso te ajudar com foco, organização e sugestões de navegação." }
        ];
    }

    function escapeHtml(value) {
        return String(value)
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/\"/g, "&quot;");
    }

    function renderAssistantMessages() {
        if (!assistantMessages) return;
        assistantMessages.innerHTML = assistantConversation
            .map((message) => `<div class="assistant-msg assistant-msg--${message.role}">${escapeHtml(message.text)}</div>`)
            .join("");
        assistantMessages.scrollTop = assistantMessages.scrollHeight;
    }

    function saveAssistantConversation() {
        localStorage.setItem(ASSISTANT_STORAGE_KEY, JSON.stringify(assistantConversation));
    }

    function openAssistantPanel() {
        if (!assistantPanel) return;
        assistantPanel.classList.add("assistant-panel--open");
        assistantPanel.setAttribute("aria-hidden", "false");
        document.body.classList.add("assistant-open");
        if (assistantToggle) assistantToggle.classList.add("is-active");
        localStorage.setItem(ASSISTANT_OPEN_KEY, "1");
        if (assistantInput) assistantInput.focus();
    }

    function closeAssistantPanel() {
        if (!assistantPanel) return;
        assistantPanel.classList.remove("assistant-panel--open");
        assistantPanel.setAttribute("aria-hidden", "true");
        document.body.classList.remove("assistant-open");
        if (assistantToggle) assistantToggle.classList.remove("is-active");
        localStorage.setItem(ASSISTANT_OPEN_KEY, "0");
    }

    function answerAssistant(prompt) {
        const text = prompt.trim().toLowerCase();

        // Lê dados reais do localStorage para contextualizar a resposta
        let todos = [];
        let metas = [];
        try { todos = JSON.parse(localStorage.getItem("nexus_todos") || "[]"); } catch (e) { /* ignore */ }
        try { metas = JSON.parse(localStorage.getItem("nexus_metas") || "[]"); } catch (e) { /* ignore */ }

        const doneTodos = todos.filter((t) => t.done).length;
        const pendingTodos = todos.filter((t) => !t.done).length;
        const totalTodos = todos.length;
        const conclusionRate = totalTodos > 0 ? Math.round((doneTodos / totalTodos) * 100) : 0;
        const avgMetaProg = metas.length > 0
            ? Math.round(metas.reduce((acc, m) => acc + (m.prog || 0), 0) / metas.length)
            : 0;

        if (text.includes("resumo") || text.includes("semana") || text.includes("como estou")) {
            if (totalTodos === 0 && metas.length === 0) {
                return "Ainda não há dados registrados. Adicione tarefas e metas no Dashboard para eu poder analisar seu fluxo.";
            }
            return `Aqui está seu resumo: você tem ${totalTodos} tarefa${totalTodos !== 1 ? "s" : ""} registrada${totalTodos !== 1 ? "s" : ""}, concluiu ${doneTodos} (${conclusionRate}%) e tem ${pendingTodos} pendente${pendingTodos !== 1 ? "s" : ""}. Suas metas estão com média de ${avgMetaProg}% de progresso.`;
        }

        if (text.includes("tarefa") || text.includes("organizar") || text.includes("pendente")) {
            if (pendingTodos === 0) {
                return "Parabéns! Você não tem tarefas pendentes no momento. Que tal adicionar novos desafios ao seu dia?";
            }
            return `Você tem ${pendingTodos} tarefa${pendingTodos !== 1 ? "s" : ""} pendente${pendingTodos !== 1 ? "s" : ""}. Dica: comece pela mais importante, use ciclos de 25 minutos e evite multitarefa.`;
        }

        if (text.includes("meta") || text.includes("objetivo") || text.includes("progresso")) {
            if (metas.length === 0) {
                return "Você ainda não tem metas cadastradas. Acesse o widget 'Meta do Mês' no Dashboard para adicionar seus objetivos.";
            }
            const quaseFeitas = metas.filter((m) => (m.prog || 0) >= 80);
            if (quaseFeitas.length > 0) {
                return `Suas metas estão com ${avgMetaProg}% de progresso médio. ${quaseFeitas.length} meta${quaseFeitas.length !== 1 ? "s estão" : " está"} acima de 80% — um esforço final pode fechá-la${quaseFeitas.length !== 1 ? "s" : ""}!`;
            }
            return `Você tem ${metas.length} meta${metas.length !== 1 ? "s" : ""} com progresso médio de ${avgMetaProg}%. Continue registrando avanços para acompanhar sua evolução.`;
        }

        if (text.includes("foco") || text.includes("produtividade") || text.includes("concentração")) {
            return "Para ganhar foco: use ciclos de 25 minutos (Pomodoro), elimine notificações durante o bloco e registre o próximo passo antes de começar. O botão 🍅 no Dashboard abre o modo foco.";
        }

        if (text.includes("nota") || text.includes("ideia") || text.includes("second brain")) {
            return "O Second Brain é o lugar para capturar ideias e aprendizados. Acesse pelo menu lateral ou pelo atalho no Dashboard para registrar seus insights.";
        }

        // Resposta genérica contextualizada
        if (totalTodos > 0 || metas.length > 0) {
            return `Posso ajudar você a analisar seu fluxo. Atualmente você tem ${pendingTodos} tarefa${pendingTodos !== 1 ? "s" : ""} pendente${pendingTodos !== 1 ? "s" : ""} e ${metas.length} meta${metas.length !== 1 ? "s" : ""} em andamento. Experimente perguntar sobre tarefas, metas, foco ou pedir um resumo.`;
        }
        return "Estou aqui para apoiar sua rotina. Adicione tarefas e metas no Dashboard e eu poderei analisar seu progresso. Experimente perguntar: 'Como estou?' ou 'Minhas tarefas'.";
    }

    function sendAssistantPrompt(prompt) {
        const value = prompt.trim();
        if (!value) return;
        assistantConversation.push({ role: "user", text: value });
        saveAssistantConversation();
        renderAssistantMessages();
        window.setTimeout(() => {
            assistantConversation.push({ role: "bot", text: answerAssistant(value) });
            saveAssistantConversation();
            renderAssistantMessages();
        }, 220);
    }

    if (assistantToggle) {
        assistantToggle.addEventListener("click", (event) => {
            event.stopPropagation();
            if (assistantPanel && assistantPanel.classList.contains("assistant-panel--open")) {
                closeAssistantPanel();
            } else {
                openAssistantPanel();
            }
        });
    }

    if (assistantClose) assistantClose.addEventListener("click", closeAssistantPanel);
    if (assistantPanel) {
        assistantPanel.addEventListener("click", (event) => {
            if (event.target === assistantPanel) closeAssistantPanel();
        });
    }

    if (assistantForm) {
        assistantForm.addEventListener("submit", (event) => {
            event.preventDefault();
            if (assistantInput) sendAssistantPrompt(assistantInput.value);
            if (assistantInput) assistantInput.value = "";
        });
    }

    assistantChips.forEach((chip) => {
        chip.addEventListener("click", () => sendAssistantPrompt(chip.dataset.prompt));
    });

    document.addEventListener("click", (event) => {
        if (assistantPanel && assistantPanel.classList.contains("assistant-panel--open") && !assistantPanel.contains(event.target) && event.target !== assistantToggle) {
            closeAssistantPanel();
        }
    });

    document.addEventListener("keydown", (event) => {
        if (event.key === "Escape" && assistantPanel && assistantPanel.classList.contains("assistant-panel--open")) {
            closeAssistantPanel();
        }
    });

    renderAssistantMessages();
    if (localStorage.getItem(ASSISTANT_OPEN_KEY) === "1") {
        openAssistantPanel();
    }

    // Lista ordenada de temas disponíveis (cicla ao clicar)
    const THEME_ORDER = ["light", "dark", "classico", "cyberpunk"];

    // Rótulos/ícones de cada tema (para o botão mostrar o próximo)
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

    // Aplica o tema salvo no carregamento
    function initTheme() {
        const saved = normalizeTheme(localStorage.getItem("nexus_theme") || "light");
        applyTheme(saved, false);
    }

    function applyTheme(theme, persist) {
        theme = normalizeTheme(theme);
        if (persist !== false) persist = true;
        document.documentElement.setAttribute("data-theme", theme);
        if (persist) localStorage.setItem("nexus_theme", theme);

        // Marca o tema ativo no menu
        themeOptions.forEach((opt) => {
            opt.classList.toggle("is-active", opt.dataset.theme === theme);
        });

        // Atualiza o ícone do toggle para o PRÓXIMO tema (dica de navegação)
        if (themeToggle) {
            const idx = THEME_ORDER.indexOf(theme);
            const next = THEME_ORDER[(idx + 1) % THEME_ORDER.length];
            const meta = THEME_META[next];
            themeToggle.textContent = meta ? meta.icon : "🎨";
            themeToggle.title = `Tema: ${(THEME_META[theme] || { label: theme }).label} · Próximo: ${meta ? meta.label : ""}`;
        }
    }

    // Abre/fecha o dropdown ao clicar no botão do tema
    if (themeToggle && themePicker) {
        themeToggle.addEventListener("click", (e) => {
            e.stopPropagation();
            const isOpen = themePicker.classList.toggle("is-open");
            if (themeMenu) themeMenu.hidden = !isOpen;
        });
    }

    // Seleciona um tema diretamente pela lista
    themeOptions.forEach((opt) => {
        opt.addEventListener("click", () => {
            applyTheme(opt.dataset.theme);
            if (themePicker) themePicker.classList.remove("is-open");
            if (themeMenu) themeMenu.hidden = true;
        });
    });

    // Fecha o dropdown ao clicar fora
    document.addEventListener("click", (e) => {
        if (themePicker && !themePicker.contains(e.target)) {
            themePicker.classList.remove("is-open");
            if (themeMenu) themeMenu.hidden = true;
        }
    });

    // Esc fecha o dropdown
    document.addEventListener("keydown", (e) => {
        if (e.key === "Escape" && themePicker) {
            themePicker.classList.remove("is-open");
            if (themeMenu) themeMenu.hidden = true;
        }
    });

    initTheme();

    /* ============================================================
       3. RELÓGIO
       ============================================================ */
    const WEEKDAYS = ["Domingo", "Segunda-feira", "Terça-feira", "Quarta-feira", "Quinta-feira", "Sexta-feira", "Sábado"];
    const MONTHS = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"];

    const clockTime = document.getElementById("clockTime");
    const clockWeekday = document.getElementById("clockWeekday");
    const clockFullDate = document.getElementById("clockFullDate");

    function updateClock() {
        const now = new Date();
        if (clockTime) clockTime.textContent = now.toLocaleTimeString("pt-BR", { hour12: false });
        if (clockWeekday) clockWeekday.textContent = WEEKDAYS[now.getDay()];
        if (clockFullDate) clockFullDate.textContent = `${now.getDate()} de ${MONTHS[now.getMonth()]} de ${now.getFullYear()}`;
    }
    updateClock();
    setInterval(updateClock, 1000);

    /* ============================================================
       4. CALENDÁRIO
       ============================================================ */
    const calGrid = document.getElementById("calGrid");
    const calMonthLabel = document.getElementById("calMonthLabel");
    const calPrev = document.getElementById("calPrev");
    const calNext = document.getElementById("calNext");
    const calTaskInput = document.getElementById("calTask");
    const calAddBtn = document.getElementById("calAddBtn");
    const calTasks = document.getElementById("calTasks");

    let calDate = new Date();
    let storedTasks = JSON.parse(localStorage.getItem("nexus_cal_tasks") || "[]");

    function renderCalendar() {
        if (!calMonthLabel || !calGrid) return;
        const year = calDate.getFullYear();
        const month = calDate.getMonth();
        calMonthLabel.textContent = `${MONTHS[month]} ${year}`;

        const firstDay = new Date(year, month, 1).getDay();
        const daysInMonth = new Date(year, month + 1, 0).getDate();
        const today = new Date();

        let html = WEEKDAYS.map((d) => `<span class="cal-dow">${d.slice(0, 3)}</span>`).join("");
        for (let i = 0; i < firstDay; i++) html += `<span class="cal-day cal-day--other"></span>`;
        for (let d = 1; d <= daysInMonth; d++) {
            const isToday = d === today.getDate() && month === today.getMonth() && year === today.getFullYear();
            html += `<span class="cal-day${isToday ? " cal-day--today" : ""}" data-day="${d}">${d}</span>`;
        }
        calGrid.innerHTML = html;
        renderTasks();
    }

    function renderTasks() {
        if (!calTasks) return;
        calTasks.innerHTML = "";
        const key = `${calDate.getFullYear()}-${calDate.getMonth()}`;
        storedTasks.filter((t) => t.key === key).forEach((t) => {
            const li = document.createElement("li");
            li.textContent = `Dia ${t.day}: ${t.text}`;
            calTasks.appendChild(li);
        });
    }

    function addTask() {
        if (!calTaskInput) return;
        const text = calTaskInput.value.trim();
        if (!text) return;
        const key = `${calDate.getFullYear()}-${calDate.getMonth()}`;
        storedTasks.push({ key, day: calDate.getDate(), text });
        localStorage.setItem("nexus_cal_tasks", JSON.stringify(storedTasks));
        calTaskInput.value = "";
        renderTasks();
    }

    if (calPrev) calPrev.addEventListener("click", () => { calDate.setMonth(calDate.getMonth() - 1); renderCalendar(); });
    if (calNext) calNext.addEventListener("click", () => { calDate.setMonth(calDate.getMonth() + 1); renderCalendar(); });
    if (calAddBtn) calAddBtn.addEventListener("click", addTask);
    if (calTaskInput) calTaskInput.addEventListener("keydown", (e) => { if (e.key === "Enter") addTask(); });
    renderCalendar();

/* ============================================================
       4.5 RESUMO FINANCEIRO — cálculo automático
       ============================================================ */
    const finIn = document.getElementById("finIn");
    const finOut = document.getElementById("finOut");
    const finInv = document.getElementById("finInv");
    const finBal = document.getElementById("finBal");

    function formatBRL(v) {
        return v.toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
    }

function updateFinance() {
        if (!finBal) return;
        const receitas = parseFloat(finIn && finIn.value ? finIn.value : 0) || 0;
        const despesas = parseFloat(finOut && finOut.value ? finOut.value : 0) || 0;
        const invest = parseFloat(finInv && finInv.value ? finInv.value : 0) || 0;
        const saldo = receitas - despesas + invest;
        finBal.textContent = formatBRL(saldo);
        // Salvar valores no localStorage
        localStorage.setItem("nexus_fin_in", finIn ? finIn.value : "");
        localStorage.setItem("nexus_fin_out", finOut ? finOut.value : "");
        localStorage.setItem("nexus_fin_inv", finInv ? finInv.value : "");
        updateFinanceDonut(receitas, despesas, invest);
    }

    // Atualiza o gráfico donut financeiro com base nos valores
    function updateFinanceDonut(receitas, despesas, invest) {
        const segIn = document.getElementById("finSegIn");
        const segOut = document.getElementById("finSegOut");
        const segInv = document.getElementById("finSegInv");
        const totalEl = document.getElementById("finDonutTotal");
        if (!segIn || !segOut || !segInv) return;

        const total = receitas + despesas + invest;
        const C = 2 * Math.PI * 15.9; // circunferência do círculo (r=15.9)

        function setSeg(el, value, color) {
            if (total <= 0 || value <= 0) {
                el.style.strokeDasharray = "0 " + C;
                el.style.strokeDashoffset = "0";
                return;
            }
            const frac = value / total;
            el.style.strokeDasharray = (frac * C) + " " + C;
            el.style.strokeDashoffset = "0";
        }

        setSeg(segIn, receitas, "var(--color-success)");
        setSeg(segOut, despesas, "var(--color-error)");
        setSeg(segInv, invest, "var(--color-primary)");

        if (totalEl) totalEl.textContent = formatBRL(total);
    }

    // Carregar valores salvos
    if (finIn && localStorage.getItem("nexus_fin_in")) finIn.value = localStorage.getItem("nexus_fin_in");
    if (finOut && localStorage.getItem("nexus_fin_out")) finOut.value = localStorage.getItem("nexus_fin_out");
    if (finInv && localStorage.getItem("nexus_fin_inv")) finInv.value = localStorage.getItem("nexus_fin_inv");

    if (finIn) finIn.addEventListener("input", updateFinance);
    if (finOut) finOut.addEventListener("input", updateFinance);
    if (finInv) finInv.addEventListener("input", updateFinance);
    updateFinance();

/* ============================================================
       5. WIDGETS RÁPIDOS (navegação)
       ============================================================ */
    document.querySelectorAll(".qmini").forEach((btn) => {
        btn.addEventListener("click", () => {
            // O widget Pomodoro abre o Modo Foco (overlay) em vez de navegar
            if (btn.id === "pomoFocusBtn") {
                openFocusMode();
                return;
            }
            const app = btn.dataset.open;
            if (app === "terminal") {
                window.location.href = "app.html?app=terminal";
                return;
            }
            window.location.href = `app.html?app=${app}`;
        });
    });

    /* ============================================================
       5.1 MODO FOCO — Pomodoro + Tarefa Atual (overlay tela cheia)
       ============================================================ */
    const focusOverlay = document.getElementById("focusOverlay");
    const focusClose = document.getElementById("focusClose");
    const focusTimer = document.getElementById("focusTimer");
    const focusModeLabel = document.getElementById("focusModeLabel");
    const focusTaskSelect = document.getElementById("focusTaskSelect");
    const focusStartBtn = document.getElementById("focusStartBtn");
    const focusResetBtn = document.getElementById("focusResetBtn");
    const focusCycleText = document.getElementById("focusCycleText");

    const FOCUS_WORK = 25 * 60;   // 25 min
    const FOCUS_BREAK = 5 * 60;   // 5 min
    const FOCUS_CYCLES = 4;

    let focusTimerId = null;
    let focusRemaining = FOCUS_WORK;
    let focusRunning = false;
    let focusIsBreak = false;
    let focusCycle = 1;

    // Lê as tarefas pendentes da lista "Tarefa do Dia"
    function getTodoTasks() {
        const todoList = document.getElementById("todoList");
        const tasks = [];
        if (todoList) {
            todoList.querySelectorAll("li").forEach((li) => {
                const cb = li.querySelector('input[type="checkbox"]');
                const textEl = li.querySelector("label");
                if (!textEl) return;
                // Ignora tarefas já concluídas (checkbox marcado)
                if (cb && cb.checked) return;
                const text = textEl.textContent.trim().replace(/\s+/g, " ");
                if (text) tasks.push(text);
            });
        }
        return tasks;
    }

    function renderFocusTasks() {
        const tasks = getTodoTasks();
        const current = focusTaskSelect.value;
        focusTaskSelect.innerHTML = tasks.length
            ? tasks.map((t, i) => `<option value="${i}">${escapeHtml(t)}</option>`).join("")
            : `<option value="">Nenhuma tarefa pendente</option>`;
        // Tenta preservar a seleção anterior
        if (tasks.length) {
            const idx = parseInt(current, 10);
            focusTaskSelect.value = (idx >= 0 && idx < tasks.length) ? idx : 0;
        }
    }

    function formatFocusTime(sec) {
        const m = String(Math.floor(sec / 60)).padStart(2, "0");
        const s = String(sec % 60).padStart(2, "0");
        return `${m}:${s}`;
    }

    function updateFocusUI() {
        if (focusTimer) focusTimer.textContent = formatFocusTime(focusRemaining);
        if (focusModeLabel) focusModeLabel.textContent = focusIsBreak ? "☕ Pausa" : "🎯 Foco";
        if (focusCycleText) focusCycleText.textContent = `Ciclo ${focusCycle}/${FOCUS_CYCLES}`;
        if (focusStartBtn) focusStartBtn.textContent = focusRunning ? "⏸ Pausar" : "▶ Iniciar Foco";
    }

    function tickFocus() {
        focusRemaining--;
        if (focusRemaining <= 0) {
            // Troca entre foco e pausa
            if (!focusIsBreak) {
                // Foco terminou -> pausa
                focusIsBreak = true;
                focusRemaining = FOCUS_BREAK;
            } else {
                // Pausa terminou -> próximo ciclo de foco
                focusIsBreak = false;
                focusCycle = (focusCycle % FOCUS_CYCLES) + 1;
                // Após o 4º ciclo, volta ao início
                if (focusCycle === 1) {
                    stopFocusTimer();
                    focusRemaining = FOCUS_WORK;
                    updateFocusUI();
                    return;
                }
                focusRemaining = FOCUS_WORK;
            }
        }
        updateFocusUI();
    }

    function startFocusTimer() {
        if (focusTimerId) return;
        focusRunning = true;
        focusTimerId = setInterval(tickFocus, 1000);
        updateFocusUI();
    }

    function stopFocusTimer() {
        if (focusTimerId) {
            clearInterval(focusTimerId);
            focusTimerId = null;
        }
        focusRunning = false;
        updateFocusUI();
    }

    function resetFocusTimer() {
        stopFocusTimer();
        focusRemaining = FOCUS_WORK;
        focusIsBreak = false;
        focusCycle = 1;
        updateFocusUI();
    }

    function openFocusMode() {
        renderFocusTasks();
        resetFocusTimer();
        if (focusOverlay) focusOverlay.hidden = false;
    }

    function closeFocusMode() {
        stopFocusTimer();
        if (focusOverlay) focusOverlay.hidden = true;
    }

    if (focusClose) focusClose.addEventListener("click", closeFocusMode);
    if (focusOverlay) {
        focusOverlay.addEventListener("click", (e) => {
            if (e.target === focusOverlay) closeFocusMode();
        });
    }
    if (focusStartBtn) {
        focusStartBtn.addEventListener("click", () => {
            if (focusRunning) {
                stopFocusTimer();
            } else {
                // Se não há tarefa selecionada (nenhuma pendente), ainda permite focar
                startFocusTimer();
            }
        });
    }
    if (focusResetBtn) focusResetBtn.addEventListener("click", resetFocusTimer);
    if (focusTaskSelect) focusTaskSelect.addEventListener("change", renderFocusTasks);

    // Esc (tecla) fecha o modo foco
    document.addEventListener("keydown", (e) => {
        if (e.key === "Escape" && focusOverlay && !focusOverlay.hidden) {
            closeFocusMode();
        }
    });

    /* ============================================================
       6. GRÁFICO PROGRESSO SEMANAL
       ============================================================ */
    const weeklyChart = document.getElementById("weeklyChart");
    const wTabs = document.querySelectorAll(".wtab");
    const weekData = [40, 65, 55, 80, 70, 90, 60];
    const DAYS = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"];

    function renderChart(labels, data) {
        if (!weeklyChart) return;
        weeklyChart.innerHTML = "";
        const max = Math.max(...data, 1);
data.forEach((v, i) => {
            const bar = document.createElement("div");
            bar.className = "chart-bar";
            bar.style.height = (v / max * 100) + "%";
            bar.innerHTML = `<span class="chart-val">${v}%</span><span>${labels[i]}</span>`;
            bar.title = `${labels[i]}: ${v}%`;
            weeklyChart.appendChild(bar);
        });
    }

    if (wTabs) {
        wTabs.forEach((tab) => {
            tab.addEventListener("click", () => {
                wTabs.forEach((t) => t.classList.remove("wtab--active"));
                tab.classList.add("wtab--active");
                renderChart(DAYS, weekData);
            });
        });
    }
    renderChart(DAYS, weekData);

    /* ============================================================
       7. MÚSICA — refletir serviço configurado
       ============================================================ */
    const musicService = localStorage.getItem("nexus_music_service");
    const musicName = localStorage.getItem("nexus_music_name");

    const musicGrid = document.getElementById("musicGrid");
    const mpTitle = document.getElementById("mpTitle");
    const mpArtist = document.getElementById("mpArtist");
    const mpPlayBtn = document.getElementById("mpPlayBtn");

    // Rótulos/URLs vindos de music.js (fonte única). Fallback caso
    //         music.js não tenha sido carregado.
    const MUSIC_LABELS = window.NEXUS_MUSIC_SERVICES || {
        youtube: "YouTube Music", spotify: "Spotify", deezer: "Deezer", soundcloud: "SoundCloud"
    };
    const MUSIC_URLS = window.NEXUS_MUSIC_URLS || {
        youtube: "https://music.youtube.com", spotify: "https://open.spotify.com",
        deezer: "https://www.deezer.com", soundcloud: "https://soundcloud.com"
    };

    if (musicGrid) {
        musicGrid.querySelectorAll(".music-item").forEach((btn) => {
            btn.addEventListener("click", () => {
                localStorage.setItem("nexus_music_service", btn.dataset.service);
                localStorage.setItem("nexus_music_name", MUSIC_LABELS[btn.dataset.service] || btn.dataset.service);
                if (mpTitle) mpTitle.textContent = `Conectado ao ${MUSIC_LABELS[btn.dataset.service]}`;
                if (mpArtist) mpArtist.textContent = "Clique em ▶ para tocar";
                if (mpPlayBtn) mpPlayBtn.disabled = false;
            });
        });
    }

    if (musicService && mpTitle) {
        mpTitle.textContent = `Conectado ao ${musicName || musicService}`;
        if (mpArtist) mpArtist.textContent = "Clique em ▶ para tocar";
        if (mpPlayBtn) mpPlayBtn.disabled = false;
    }

    if (mpPlayBtn) {
        mpPlayBtn.addEventListener("click", () => {
            const service = localStorage.getItem("nexus_music_service") || "spotify";
            window.open(MUSIC_URLS[service] || MUSIC_URLS.spotify, "_blank");
        });
    }

    /* ============================================================
       8. TAREFA DO DIA + CONQUISTAS
       ============================================================ */
    const todoAdd = document.getElementById("todoAdd");
    const todoList = document.getElementById("todoList");
    const todoTabs = document.querySelectorAll(".todo-tab");
    const streakValue = document.getElementById("streakValue");
    const goalsValue = document.getElementById("goalsValue");
    const evolutionValue = document.getElementById("evolutionValue");

    const TODO_STORAGE_KEY = "nexus_todos";
    let todoFilter = "pending";
    let todos = JSON.parse(localStorage.getItem(TODO_STORAGE_KEY) || "[]");
    let todosApiEnabled = false;
    const defaultTodos = [
        { id: Date.now(), text: "Revisar projeto Nexus", done: false, createdAt: Date.now() },
        { id: Date.now() + 1, text: "Estudar FastAPI 30min", done: false, createdAt: Date.now() },
        { id: Date.now() + 2, text: "Treinar 1h", done: true, createdAt: Date.now() }
    ];
    if (!todos.length) todos = defaultTodos;

    function saveTodos() {
        localStorage.setItem(TODO_STORAGE_KEY, JSON.stringify(todos));
    }

    function mapApiTask(task) {
        return { id: task.id, text: task.title, done: task.completed, createdAt: task.created_at };
    }

    async function loadTodosFromApi() {
        if (!window.NexusApi || !window.NexusApi.resourceList || !window.NexusApi.getToken()) return;
        try {
            const legacy = localStorage.getItem(TODO_STORAGE_KEY);
            if (legacy && !await window.NexusApi.migrateLegacy(
                "tasks",
                TODO_STORAGE_KEY,
                todos.map((todo) => ({ title: todo.text, completed: Boolean(todo.done) }))
            )) return;
            const remote = await window.NexusApi.resourceList("tasks");
            window.NexusApi.preserveLocalBackup(TODO_STORAGE_KEY);
            todos = remote.map(mapApiTask);
            todosApiEnabled = true;
            saveTodos();
            renderTodos();
        } catch (error) {
            window.NexusApi.reportSyncStatus(
                `Tarefas não sincronizadas. Os dados permanecem neste navegador. ${error.message}`,
                true
            );
        }
    }

    async function syncTodo(task) {
        if (!todosApiEnabled) return;
        try {
            await window.NexusApi.resourceUpdate("tasks", task.id, { completed: task.done });
        } catch (error) {
            todosApiEnabled = false;
            window.NexusApi.reportSyncStatus(
                `A tarefa foi alterada apenas neste navegador; não foi sincronizada. ${error.message}`,
                true
            );
        }
    }

    function getVisibleTodos() {
        if (todoFilter === "done") return todos.filter((todo) => todo.done);
        if (todoFilter === "active") return todos.filter((todo) => !todo.done);
        return todos.filter((todo) => !todo.done);
    }

    function updateAchievements() {
        const completed = todos.filter((todo) => todo.done).length;
        const pending = todos.filter((todo) => !todo.done).length;
        const streak = Math.min(7, completed + 1);
        const goals = Math.min(10, completed);
        const evolution = Math.min(100, Math.round((completed / Math.max(1, todos.length)) * 100));

        if (streakValue) streakValue.textContent = streak;
        if (goalsValue) goalsValue.textContent = goals;
        if (evolutionValue) evolutionValue.textContent = `${evolution}%`;

        const achievementText = `${completed} concluídas · ${pending} pendentes`;
        if (evolutionValue) evolutionValue.title = achievementText;
    }

    function renderTodos() {
        if (!todoList) return;
        const visible = getVisibleTodos();
        if (!visible.length) {
            todoList.innerHTML = '<li class="todo-empty">Nenhuma tarefa para esta aba.</li>';
            updateAchievements();
            return;
        }

        todoList.innerHTML = visible.map((todo) => `
            <li class="${todo.done ? "is-done" : ""}" data-id="${todo.id}">
                <label>
                    <input type="checkbox" ${todo.done ? "checked" : ""} data-id="${todo.id}" />
                    <span>${escapeHtml(todo.text)}</span>
                </label>
                <button type="button" class="todo-del" data-id="${todo.id}" title="Remover">🗑️</button>
            </li>`).join("");

        updateAchievements();
    }

    // NOTA: escapeHtml ja esta definido no topo (linha ~72). A duplicata
    //         que existia aqui foi removida (strict mode = SyntaxError).

    if (todoAdd && todoList) {
        todoAdd.addEventListener("click", async () => {
            const text = prompt("Nova tarefa do dia:");
            if (!text || !text.trim()) return;
            const localTask = { id: Date.now(), text: text.trim(), done: false, createdAt: Date.now() };
            if (todosApiEnabled) {
                try {
                    const created = await window.NexusApi.resourceCreate("tasks", { title: localTask.text, completed: false });
                    localTask.id = created.id;
                    window.NexusApi.clearSyncStatus();
                } catch (error) {
                    todosApiEnabled = false;
                    window.NexusApi.reportSyncStatus(
                        `A tarefa não chegou ao servidor. Ela foi mantida neste navegador. ${error.message}`,
                        true
                    );
                }
            }
            todos.unshift(localTask);
            saveTodos();
            renderTodos();
        });
    }

    if (todoTabs.length) {
        todoTabs.forEach((tab) => {
            tab.addEventListener("click", () => {
                todoTabs.forEach((item) => item.classList.remove("todo-tab--active"));
                tab.classList.add("todo-tab--active");
                todoFilter = tab.dataset.filter || "pending";
                renderTodos();
            });
        });
    }

    if (todoList) {
        todoList.addEventListener("change", async (event) => {
            const checkbox = event.target.closest('input[type="checkbox"]');
            if (!checkbox) return;
            const id = Number(checkbox.dataset.id);
            const task = todos.find((item) => item.id === id);
            if (!task) return;
            const previousDone = task.done;
            if (todosApiEnabled) {
                try {
                    await window.NexusApi.resourceUpdate("tasks", task.id, { completed: checkbox.checked });
                    window.NexusApi.clearSyncStatus();
                } catch (error) {
                    todosApiEnabled = false;
                    checkbox.checked = previousDone;
                    window.NexusApi.reportSyncStatus(
                        `A tarefa não foi sincronizada; nenhuma alteração foi aplicada no servidor. ${error.message}`,
                        true
                    );
                    return;
                }
            }
            task.done = checkbox.checked;
            saveTodos();
            renderTodos();
        });

        todoList.addEventListener("click", async (event) => {
            const btn = event.target.closest(".todo-del");
            if (!btn) return;
            const id = Number(btn.dataset.id);
            if (todosApiEnabled) {
                try {
                    await window.NexusApi.resourceDelete("tasks", id);
                    window.NexusApi.clearSyncStatus();
                } catch (error) {
                    todosApiEnabled = false;
                    window.NexusApi.reportSyncStatus(
                        `A tarefa não foi excluída do servidor. ${error.message}`,
                        true
                    );
                    return;
                }
            }
            todos = todos.filter((item) => item.id !== id);
            saveTodos();
            renderTodos();
        });
    }

    renderTodos();
    loadTodosFromApi();

    /* ============================================================
       9. VISÃO GERAL — legenda interativa do radar
       ============================================================ */
    const radarLabels = document.querySelectorAll(".radar-labels text");
    const radarLegend = document.getElementById("radarLegend");

    function setRadarActive(ind, active) {
        radarLabels.forEach((t, i) => {
            if (i === ind) t.classList.toggle("radar-label--active", active);
        });
    }

    if (radarLegend) {
        radarLegend.querySelectorAll(".radar-legend__item").forEach((item) => {
            item.addEventListener("mouseenter", () => {
                const ind = parseInt(item.dataset.ind, 10);
                item.classList.add("radar-legend__item--active");
                setRadarActive(ind, true);
            });
            item.addEventListener("mouseleave", () => {
                item.classList.remove("radar-legend__item--active");
                setRadarActive(parseInt(item.dataset.ind, 10), false);
            });
            item.addEventListener("click", () => {
                const ind = parseInt(item.dataset.ind, 10);
                const isActive = item.classList.toggle("radar-legend__item--active");
                setRadarActive(ind, isActive);
            });
        });
    }

    /* ============================================================
       10. META DO MÊS — CRUD com categorias + localStorage
       ============================================================ */
    const META_CATS = ["desenvolvimento", "networking", "hobbie", "outros"];
    const META_STORAGE_KEY = "nexus_metas";

    // Carrega metas salvas ou inicializa com dados de exemplo
    function loadMetas() {
        const raw = localStorage.getItem(META_STORAGE_KEY);
        if (raw) {
            try { return JSON.parse(raw); } catch (e) { /* ignore */ }
        }
        return [
            { id: Date.now() + 1, cat: "desenvolvimento", text: "Concluir projeto Nexus", prog: 80 },
            { id: Date.now() + 2, cat: "outros", text: "Ler 2 livros", prog: 50 },
            { id: Date.now() + 3, cat: "outros", text: "Economizar R$500", prog: 30 }
        ];
    }

    let metas = loadMetas();
    let metasApiEnabled = false;

    function saveMetas() {
        localStorage.setItem(META_STORAGE_KEY, JSON.stringify(metas));
    }

    function encodeMetaDescription(meta) {
        return JSON.stringify({ cat: meta.cat || "outros", prog: Number(meta.prog) || 0 });
    }

    function mapApiGoal(goal) {
        let cat = "outros";
        let prog = goal.completed ? 100 : 0;
        if (goal.description) {
            try {
                const parsed = JSON.parse(goal.description);
                if (parsed && typeof parsed === "object") {
                    if (META_CATS.includes(parsed.cat)) cat = parsed.cat;
                    if (Number.isFinite(Number(parsed.prog))) prog = Math.max(0, Math.min(100, Number(parsed.prog)));
                }
            } catch (error) {
                // Descrições legadas sem JSON mantêm categoria padrão.
            }
        }
        return { id: goal.id, cat, text: goal.title, prog };
    }

    async function loadMetasFromApi() {
        if (!window.NexusApi || !window.NexusApi.resourceList || !window.NexusApi.getToken()) return;
        try {
            const legacy = localStorage.getItem(META_STORAGE_KEY);
            if (legacy && !await window.NexusApi.migrateLegacy(
                "goals",
                META_STORAGE_KEY,
                metas.map((meta) => ({
                    title: meta.text,
                    description: encodeMetaDescription(meta),
                    completed: Number(meta.prog) >= 100
                }))
            )) return;
            const remote = await window.NexusApi.resourceList("goals");
            window.NexusApi.preserveLocalBackup(META_STORAGE_KEY);
            metas = remote.map(mapApiGoal);
            metasApiEnabled = true;
            saveMetas();
            renderMetas();
        } catch (error) {
            window.NexusApi.reportSyncStatus(
                `Metas não sincronizadas. Os dados permanecem neste navegador. ${error.message}`,
                true
            );
        }
    }

    async function syncMetaCreate(meta) {
        if (!metasApiEnabled) return;
        try {
            const created = await window.NexusApi.resourceCreate("goals", {
                title: meta.text,
                description: encodeMetaDescription(meta),
                completed: meta.prog >= 100
            });
            meta.id = created.id;
            saveMetas();
            renderMetas();
        } catch (error) {
            window.NexusApi.reportSyncStatus(
                `A meta foi alterada apenas neste navegador; não foi sincronizada. ${error.message}`,
                true
            );
        }
    }

    async function syncMetaUpdate(meta) {
        if (!metasApiEnabled) return;
        try {
            await window.NexusApi.resourceUpdate("goals", meta.id, {
                title: meta.text,
                description: encodeMetaDescription(meta),
                completed: meta.prog >= 100
            });
        } catch (error) {
            window.NexusApi.reportSyncStatus(
                `A meta foi alterada apenas neste navegador; não foi sincronizada. ${error.message}`,
                true
            );
        }
    }

    async function syncMetaDelete(id) {
        if (!metasApiEnabled) return;
        try {
            await window.NexusApi.resourceDelete("goals", id);
        } catch (error) {
            window.NexusApi.reportSyncStatus(
                `A meta não foi excluída do servidor. ${error.message}`,
                true
            );
        }
    }

    // Renderiza todas as metas nas categorias
    function renderMetas() {
        document.querySelectorAll(".meta-cat").forEach((catEl) => {
            const cat = catEl.dataset.cat;
            const ul = catEl.querySelector(".meta-list--grouped");
            if (!ul) return;
            const items = metas.filter((m) => m.cat === cat);
            if (items.length === 0) {
                ul.innerHTML = `<li class="meta-empty">Nenhuma meta ainda.</li>`;
                return;
            }
            ul.innerHTML = items.map((m) => `
                <li class="meta-item" data-id="${m.id}">
                    <div class="meta-item__top">
                        <span class="meta-item__text">${escapeHtml(m.text)}</span>
                        <span class="meta-item__actions">
                            <button class="meta-edit" data-id="${m.id}" title="Editar">✏️</button>
                            <button class="meta-del" data-id="${m.id}" title="Remover">🗑️</button>
                        </span>
                    </div>
                    <div class="meta-progress"><span style="width:${m.prog}%"></span></div>
                    <span class="meta-progress-val">${m.prog}%</span>
                </li>`).join("");
        });
    }

    // Referências do formulário
    const metaForm = document.getElementById("metaForm");
    const metaAddBtn = document.getElementById("metaAddBtn");
    const metaCancel = document.getElementById("metaCancel");
    const metaCat = document.getElementById("metaCat");
    const metaText = document.getElementById("metaText");
    const metaProg = document.getElementById("metaProg");
    const metaProgVal = document.getElementById("metaProgVal");

    let editingMetaId = null;

    function openMetaForm(meta) {
        if (metaForm) metaForm.hidden = false;
        editingMetaId = meta ? meta.id : null;
        if (metaCat) metaCat.value = meta ? meta.cat : "desenvolvimento";
        if (metaText) { metaText.value = meta ? meta.text : ""; metaText.focus(); }
        if (metaProg) metaProg.value = meta ? meta.prog : 0;
        if (metaProgVal) metaProgVal.textContent = (meta ? meta.prog : 0) + "%";
    }

    function closeMetaForm() {
        if (metaForm) metaForm.hidden = true;
        editingMetaId = null;
    }

    if (metaAddBtn) metaAddBtn.addEventListener("click", () => openMetaForm(null));
    if (metaCancel) metaCancel.addEventListener("click", closeMetaForm);
    if (metaProg) metaProg.addEventListener("input", () => {
        if (metaProgVal) metaProgVal.textContent = metaProg.value + "%";
    });

    if (metaForm) {
        metaForm.addEventListener("submit", async (e) => {
            e.preventDefault();
            const text = metaText.value.trim();
            if (!text) return;
            const cat = metaCat.value;
            const prog = parseInt(metaProg.value, 10) || 0;

            if (editingMetaId) {
                const m = metas.find((x) => x.id === editingMetaId);
                if (m) {
                    m.text = text;
                    m.cat = cat;
                    m.prog = prog;
                    saveMetas();
                    renderMetas();
                    closeMetaForm();
                    await syncMetaUpdate(m);
                    return;
                }
            }

            const meta = { id: Date.now(), cat, text, prog };
            metas.push(meta);
            saveMetas();
            renderMetas();
            closeMetaForm();
            await syncMetaCreate(meta);
        });
    }

    // Delegação de eventos para editar/remover metas
    const metaCats = document.getElementById("metaCats");
    if (metaCats) metaCats.addEventListener("click", (e) => {
        const editBtn = e.target.closest(".meta-edit");
        const delBtn = e.target.closest(".meta-del");
        if (editBtn) {
            const id = parseInt(editBtn.dataset.id, 10);
            const m = metas.find((x) => x.id === id);
            if (m) openMetaForm(m);
        }
        if (delBtn) {
            const id = parseInt(delBtn.dataset.id, 10);
            metas = metas.filter((x) => x.id !== id);
            saveMetas();
            renderMetas();
            syncMetaDelete(id);
        }
    });

    renderMetas();
    loadMetasFromApi();
})();
