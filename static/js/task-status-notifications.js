(() => {
    const DISPLAY_DURATION = 20000;

    function dismissToast(toast) {
        if (!toast || toast.dataset.dismissing === "true") return;
        toast.dataset.dismissing = "true";
        toast.classList.add("is-dismissing");
        window.setTimeout(() => toast.remove(), 220);
    }

    function activateToast(toast) {
        if (toast.dataset.activated === "true") return;
        toast.dataset.activated = "true";
        let timer = window.setTimeout(() => dismissToast(toast), DISPLAY_DURATION);
        toast.addEventListener("mouseenter", () => window.clearTimeout(timer), { once: true });
        toast.addEventListener("focusin", () => window.clearTimeout(timer), { once: true });
        toast.addEventListener("mouseleave", () => { timer = window.setTimeout(() => dismissToast(toast), 1200); });
        toast.addEventListener("focusout", () => { timer = window.setTimeout(() => dismissToast(toast), 1200); });
    }

    function scan(root = document) {
        if (root.matches?.("[data-status-toast]")) activateToast(root);
        root.querySelectorAll?.("[data-status-toast]").forEach(activateToast);
    }

    function show(message, level = "success") {
        let host = document.querySelector("[data-task-status-notifications]");
        if (!host) {
            host = document.createElement("div");
            host.className = "task-status-notifications";
            host.dataset.taskStatusNotifications = "";
            host.setAttribute("aria-live", "polite");
            host.setAttribute("aria-atomic", "false");
            document.body.append(host);
        }
        const toast = document.createElement("div");
        toast.className = `task-status-toast is-${level}`;
        toast.dataset.statusToast = "";
        toast.setAttribute("role", level === "error" ? "alert" : "status");
        const icon = document.createElement("span");
        icon.className = "task-status-toast-icon";
        icon.setAttribute("aria-hidden", "true");
        icon.textContent = level === "error" ? "!" : level === "info" ? "i" : "✓";
        const text = document.createElement("span");
        text.className = "task-status-toast-message";
        text.textContent = message;
        const close = document.createElement("button");
        close.className = "task-status-toast-close";
        close.type = "button";
        close.setAttribute("aria-label", "Dismiss notification");
        close.dataset.dismissStatusToast = "";
        close.textContent = "×";
        toast.append(icon, text, close);
        host.append(toast);
        activateToast(toast);
    }

    window.SiyanaStatusNotifications = { show };

    document.addEventListener("click", (event) => {
        const closeButton = event.target.closest("[data-dismiss-status-toast]");
        if (closeButton) dismissToast(closeButton.closest("[data-status-toast]"));
    });

    scan();
    new MutationObserver((records) => records.forEach((record) => record.addedNodes.forEach((node) => {
        if (node.nodeType === Node.ELEMENT_NODE) scan(node);
    }))).observe(document.documentElement, { childList: true, subtree: true });
})();
