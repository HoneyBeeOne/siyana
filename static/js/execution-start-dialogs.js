(() => {
    const openDialog = (dialog) => {
        if (dialog && !dialog.open && typeof dialog.showModal === "function") {
            dialog.showModal();
        }
    };

    const reopenInvalidDialogs = (root = document) => {
        root.querySelectorAll("[data-reopen-start-dialog], [data-reopen-result-dialog]").forEach(openDialog);
    };

    const showStartedState = (dialog) => {
        dialog.removeAttribute("aria-busy");
        dialog.innerHTML = '<div class="execution-started-state" role="status" aria-live="polite"><div class="execution-progress-indicator" aria-hidden="true"><span></span></div><span class="detail-kicker">LIVE REPAIR ACTIVITY</span><h3>Execution in progress</h3><p>This activity has started successfully. Repair work is now in progress and its status is recorded in the execution history.</p><button class="button button-primary" type="button" data-close-execution-dialog>Close</button></div>';
        dialog.classList.add("is-started");
    };

    document.addEventListener("submit", async (event) => {
        const form = event.target.closest("form");
        if (!form) return;
        const dialog = form.closest('dialog[id^="execution-start-dialog-"]:not(.execution-result-dialog)');
        if (!dialog || !dialog.contains(form)) return;
        event.preventDefault();
        const submitButton = form.querySelector('button[type="submit"]');
        if (form.dataset.submitting === "true") return;
        form.dataset.submitting = "true";
        if (submitButton) { submitButton.disabled = true; submitButton.textContent = "Starting…"; }
        dialog.setAttribute("aria-busy", "true");
        try {
            const actionUrl = form.getAttribute("action");
            if (!actionUrl) throw new Error("The execution form is missing its submission URL.");
            const response = await fetch(actionUrl, { method: "POST", body: new FormData(form), headers: { "X-Requested-With": "XMLHttpRequest" }, credentials: "same-origin" });
            if (!response.ok) {
                const responseBody = await response.text();
                const detail = responseBody.match(/<title>(.*?)<\/title>/is)?.[1]?.trim();
                throw new Error(`The server returned ${response.status}${detail ? `: ${detail}` : "."}`);
            }
            const html = await response.text();
            const parsed = new DOMParser().parseFromString(html, "text/html");
            const responsePanel = parsed.querySelector("#task-tab-panel");
            const responseRoot = responsePanel || parsed.body;
            const currentPanel = document.querySelector("#task-tab-panel");
            const updatedContent = responsePanel ? responsePanel.innerHTML : parsed.body.innerHTML;
            if (!currentPanel || !updatedContent.trim()) throw new Error("The updated execution history could not be loaded.");
            const updatedDialog = responseRoot.querySelector(`#${CSS.escape(dialog.id)}`);
            if (updatedDialog) {
                currentPanel.innerHTML = updatedContent;
                reopenInvalidDialogs(currentPanel);
                return;
            }
            // Keep the open dialog attached to its current DOM position.
            // Refresh the tab only after the user explicitly closes the dialog.
            dialog.dataset.refreshPanelContent = updatedContent;
            showStartedState(dialog);
        } catch (error) {
            form.dataset.submitting = "false";
            if (submitButton) { submitButton.disabled = false; submitButton.textContent = "Start execution"; }
            dialog.removeAttribute("aria-busy");
            window.SiyanaStatusNotifications?.show(error.message || "Unable to start execution. Please try again.", "error");
        }
    });

    document.addEventListener("cancel", (event) => {
        if (event.target.matches("dialog.execution-start-dialog.is-started")) {
            event.preventDefault();
        }
    }, true);

    document.addEventListener("click", (event) => {
        const opener = event.target.closest("[data-open-execution-dialog]");
        if (opener) {
            openDialog(document.getElementById(opener.dataset.openExecutionDialog));
            return;
        }

        const closer = event.target.closest("[data-close-execution-dialog]");
        if (closer) {
            const dialog = closer.closest("dialog");
            const shouldRefreshPanel = dialog?.classList.contains("is-started");
            const updatedContent = dialog?.dataset.refreshPanelContent;
            dialog?.close();
            if (shouldRefreshPanel) {
                const currentPanel = document.querySelector("#task-tab-panel");
                if (currentPanel && updatedContent) currentPanel.innerHTML = updatedContent;
                dialog.remove();
            }
        }
    });

    document.addEventListener("task:tab-loaded", (event) => {
        reopenInvalidDialogs(event.target);
    });

    reopenInvalidDialogs();
})();
