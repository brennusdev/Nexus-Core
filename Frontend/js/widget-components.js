(function () {
    "use strict";
    let headingId = 0;

    class NexusWidget extends HTMLElement {
        connectedCallback() {
            this.style.display = "block";
            this.style.minWidth = "0";
            const heading = this.querySelector(".widget__title");
            if (!heading) return;
            if (!heading.id) {
                headingId += 1;
                heading.id = `nexus-widget-title-${headingId}`;
            }
            this.setAttribute("role", "region");
            this.setAttribute("aria-labelledby", heading.id);
        }
    }

    if (!customElements.get("nexus-widget")) {
        customElements.define("nexus-widget", NexusWidget);
    }

    function renderEmptyState(container, message, className) {
        const tagName = container.tagName === "UL" || container.tagName === "OL" ? "li" : "p";
        const emptyState = document.createElement(tagName);
        emptyState.className = className || "widget-empty";
        emptyState.setAttribute("role", "status");
        emptyState.textContent = message;
        container.replaceChildren(emptyState);
        return emptyState;
    }

    function renderList(container, items, renderItem, emptyMessage, emptyClass) {
        if (!Array.isArray(items) || typeof renderItem !== "function") {
            throw new TypeError("A lista do widget e sua funcao de renderizacao sao obrigatorias.");
        }
        if (!items.length) return renderEmptyState(container, emptyMessage, emptyClass);
        container.innerHTML = items.map(renderItem).join("");
        return container;
    }

    function mountAll(root) {
        const scope = root || document;
        const sections = Array.from(scope.querySelectorAll("section.widget"));
        sections.forEach((section) => {
            const widget = document.createElement("nexus-widget");
            Array.from(section.attributes).forEach((attribute) => {
                widget.setAttribute(attribute.name, attribute.value);
            });
            while (section.firstChild) widget.appendChild(section.firstChild);
            section.replaceWith(widget);
        });
        return scope.querySelectorAll("nexus-widget.widget");
    }

    window.NexusWidgets = Object.freeze({ mountAll, renderEmptyState, renderList });
    mountAll(document);
})();
