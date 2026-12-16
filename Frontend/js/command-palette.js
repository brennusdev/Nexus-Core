/* ========================================================================== 
   NEXUS CORE — Command Palette
   ========================================================================== */

(function () {
    "use strict";

    const modules = [
        { id: "dashboard", icon: "🏠", label: "Dashboard", description: "Visão geral e widgets", url: "dashboard.html", group: "Navegação" },
        { id: "life-os", icon: "🧬", label: "Life OS", description: "Rotinas, saúde e bem-estar", url: "app.html?app=life-os", group: "Navegação" },
        { id: "cyber-desk", icon: "🖥️", label: "Cyber Desk", description: "Espaço de trabalho digital", url: "app.html?app=cyber-desk", group: "Navegação" },
        { id: "code-vault", icon: "📦", label: "Code Vault", description: "Códigos e projetos", url: "app.html?app=code-vault", group: "Navegação" },
        { id: "second-brain", icon: "🧠", label: "Second Brain", description: "Notas e insights", url: "app.html?app=second-brain", group: "Navegação" },
        { id: "project-generator", icon: "🛠️", label: "Project Generator", description: "Criar e configurar projetos", url: "app.html?app=project-generator", group: "Navegação" },
        { id: "analytics-center", icon: "📈", label: "Analytics Center", description: "Métricas e relatórios", url: "app.html?app=analytics-center", group: "Navegação" },
        { id: "timeline", icon: "🕒", label: "Timeline", description: "Histórico cronológico", url: "app.html?app=timeline", group: "Navegação" },
        { id: "health-center", icon: "🩺", label: "Health Center", description: "Estado da API e integrações", url: "app.html?app=health-center", group: "Navegação" },
        { id: "automation-hub", icon: "🤖", label: "Automation Hub", description: "Processos e integrações", url: "app.html?app=automation-hub", group: "Navegação" },
        { id: "terminal", icon: "💻", label: "Terminal", description: "Terminal administrativo", url: "app.html?app=terminal", group: "Navegação" },
        { id: "database", icon: "🗄️", label: "Database", description: "Bancos de dados e conexões", url: "app.html?app=database", group: "Navegação" },
        { id: "api-hub", icon: "🔌", label: "Api Hub", description: "APIs e monitoramento", url: "app.html?app=api-hub", group: "Navegação" },
        { id: "snippets", icon: "📄", label: "Snippets", description: "Trechos de código", url: "app.html?app=snippets", group: "Navegação" },
        { id: "file-manager", icon: "📁", label: "File Manager", description: "Arquivos e pastas", url: "app.html?app=file-manager", group: "Navegação" },
        { id: "notas-rapidas", icon: "🗒️", label: "Notas Rápidas", description: "Capturar uma ideia", url: "app.html?app=notas-rapidas", group: "Navegação" },
        { id: "notificacoes", icon: "🔔", label: "Notificações", description: "Alertas da conta", url: "app.html?app=notificacoes", group: "Navegação" },
        { id: "pomodoro", icon: "🍅", label: "Modo Foco", description: "Abrir o Pomodoro", url: "app.html?app=pomodoro", group: "Ações" },
        { id: "calculadora", icon: "🧮", label: "Calculadora", description: "Cálculos rápidos", url: "app.html?app=calculadora", group: "Ferramentas" },
        { id: "conversor", icon: "💱", label: "Conversor", description: "Converter valores", url: "app.html?app=conversor", group: "Ferramentas" },
        { id: "cronometro", icon: "⏱️", label: "Cronômetro", description: "Controlar o tempo", url: "app.html?app=cronometro", group: "Ferramentas" },
        { id: "configuracoes", icon: "⚙️", label: "Configurações", description: "Preferências gerais", url: "app.html?app=configuracoes", group: "Configuração" },
        { id: "temas", icon: "🎨", label: "Temas", description: "Personalizar o visual", url: "app.html?app=temas", group: "Configuração" },
        { id: "perfil", icon: "👤", label: "Perfil", description: "Dados pessoais", url: "app.html?app=perfil", group: "Conta" },
        { id: "seguranca", icon: "🔒", label: "Segurança", description: "Senha, MFA e sessões", url: "app.html?app=seguranca", group: "Conta" },
        { id: "backup-restore", icon: "💾", label: "Backup & Restore", description: "Dados locais", url: "app.html?app=backup-restore", group: "Conta" }
    ];

    function normalize(value) {
        return String(value || "")
            .normalize("NFD")
            .replace(/[\u0300-\u036f]/g, "")
            .toLocaleLowerCase("pt-BR");
    }

    function readLocalList(key) {
        try {
            const value = JSON.parse(window.NexusApi.localDataGet(key) || "[]");
            return Array.isArray(value) ? value : [];
        } catch (error) {
            return [];
        }
    }

    function localCommands() {
        const commands = [];
        readLocalList("nexus_todos").filter((item) => !item.done).slice(0, 5).forEach((item) => {
            commands.push({
                icon: "✓", label: item.text || "Tarefa",
                description: "Abrir tarefas pendentes no Dashboard",
                url: "dashboard.html", group: "Tarefas"
            });
        });
        readLocalList("nexus_metas").slice(0, 5).forEach((item) => {
            commands.push({
                icon: "🎯", label: item.name || item.text || "Meta",
                description: "Abrir metas no Dashboard",
                url: "dashboard.html", group: "Metas"
            });
        });
        readLocalList("nexus_second_brain").slice(0, 5).forEach((item) => {
            commands.push({
                icon: "🧠", label: item.title || item.text || "Nota",
                description: "Abrir nota no Second Brain",
                url: "app.html?app=second-brain", group: "Notas"
            });
        });
        return commands;
    }

    function buildPalette() {
        if (document.getElementById("commandPalette")) return;
        const palette = document.createElement("div");
        palette.id = "commandPalette";
        palette.className = "command-palette";
        palette.hidden = true;
        palette.setAttribute("role", "dialog");
        palette.setAttribute("aria-modal", "true");
        palette.setAttribute("aria-label", "Command Palette");
        palette.innerHTML = `
            <div class="command-palette__dialog">
                <div class="command-palette__header">
                    <span class="command-palette__icon" aria-hidden="true">⌕</span>
                    <input class="command-palette__input" id="commandPaletteInput" type="text" placeholder="Buscar páginas, tarefas, metas e ações…" autocomplete="off" aria-label="Buscar no Nexus Core" />
                    <span class="command-palette__shortcut" aria-hidden="true">ESC</span>
                </div>
                <div class="command-palette__results" id="commandPaletteResults"></div>
            </div>`;
        document.body.appendChild(palette);
    }

    function init() {
        buildPalette();
        const palette = document.getElementById("commandPalette");
        const input = document.getElementById("commandPaletteInput");
        const results = document.getElementById("commandPaletteResults");
        const trigger = document.getElementById("commandPaletteTrigger");
        let filtered = [];
        let activeIndex = 0;

        function allCommands() {
            return modules.concat(localCommands());
        }

        function render(query) {
            const needle = normalize(query);
            filtered = allCommands().filter((item) => {
                const haystack = normalize(`${item.label} ${item.description} ${item.group}`);
                return !needle || haystack.includes(needle);
            }).slice(0, 30);
            activeIndex = Math.min(activeIndex, Math.max(0, filtered.length - 1));

            if (!filtered.length) {
                results.innerHTML = '<div class="command-palette__empty">Nenhum resultado encontrado.</div>';
                return;
            }

            let lastGroup = "";
            results.innerHTML = filtered.map((item, index) => {
                const heading = item.group !== lastGroup
                    ? `<div class="command-palette__group">${item.group}</div>`
                    : "";
                lastGroup = item.group;
                return `${heading}<button type="button" class="command-palette__item${index === activeIndex ? " command-palette__item--active" : ""}" data-index="${index}" role="option" aria-selected="${index === activeIndex}">
                    <span class="command-palette__item-icon" aria-hidden="true">${item.icon}</span>
                    <span><span class="command-palette__item-label">${item.label}</span><span class="command-palette__item-description">${item.description}</span></span>
                    <span class="command-palette__item-type">Abrir</span>
                </button>`;
            }).join("");
        }

        function open(initialQuery) {
            palette.hidden = false;
            activeIndex = 0;
            input.value = initialQuery || "";
            render(input.value);
            requestAnimationFrame(() => input.focus());
            if (trigger) trigger.setAttribute("aria-expanded", "true");
        }

        function close() {
            palette.hidden = true;
            if (trigger) trigger.setAttribute("aria-expanded", "false");
            if (trigger) trigger.value = "";
        }

        function execute(index) {
            const item = filtered[index];
            if (!item) return;
            close();
            if (item.url) window.location.assign(item.url);
        }

        function updateSelection(nextIndex) {
            if (!filtered.length) return;
            activeIndex = (nextIndex + filtered.length) % filtered.length;
            results.querySelectorAll(".command-palette__item").forEach((item, index) => {
                item.classList.toggle("command-palette__item--active", index === activeIndex);
                item.setAttribute("aria-selected", String(index === activeIndex));
            });
            results.querySelector(".command-palette__item--active")?.scrollIntoView({ block: "nearest" });
        }

        window.addEventListener("keydown", (event) => {
            if ((event.ctrlKey || event.metaKey) && (event.key.toLowerCase() === "k" || event.code === "KeyK")) {
                event.preventDefault();
                palette.hidden ? open("") : close();
                return;
            }
            if (event.key === "Escape" && !palette.hidden) {
                event.preventDefault();
                close();
            }
        });

        if (trigger) {
            trigger.addEventListener("focus", () => open(trigger.value));
            trigger.addEventListener("click", () => open(trigger.value));
            trigger.addEventListener("input", () => {
                open(trigger.value);
                input.value = trigger.value;
                render(trigger.value);
            });
        }

        input.addEventListener("input", () => {
            activeIndex = 0;
            render(input.value);
        });
        input.addEventListener("keydown", (event) => {
            if (event.key === "ArrowDown") {
                event.preventDefault();
                updateSelection(activeIndex + 1);
            } else if (event.key === "ArrowUp") {
                event.preventDefault();
                updateSelection(activeIndex - 1);
            } else if (event.key === "Enter") {
                event.preventDefault();
                execute(activeIndex);
            }
        });

        results.addEventListener("mousemove", (event) => {
            const item = event.target.closest(".command-palette__item");
            if (item) updateSelection(Number(item.dataset.index));
        });
        results.addEventListener("click", (event) => {
            const item = event.target.closest(".command-palette__item");
            if (item) execute(Number(item.dataset.index));
        });
        palette.addEventListener("click", (event) => {
            if (event.target === palette) close();
        });
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", init);
    } else {
        init();
    }
})();
