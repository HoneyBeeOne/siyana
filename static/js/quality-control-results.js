(() => {
    const panel = document.getElementById("task-tab-panel");
    if (!panel) return;

    panel.addEventListener("submit", async (event) => {
        const form = event.target.closest(".quality-control-result-form");
        if (!form) return;

        event.preventDefault();
        if (form.dataset.submitting === "true") return;

        const submitButton = form.querySelector('button[type="submit"]');
        const originalLabel = submitButton?.textContent || "Record check result";
        form.dataset.submitting = "true";
        if (submitButton) {
            submitButton.disabled = true;
            submitButton.textContent = "Saving…";
        }
        panel.setAttribute("aria-busy", "true");

        try {
            const response = await fetch(form.getAttribute("action"), {
                method: "POST",
                body: new FormData(form),
                headers: { "X-Requested-With": "XMLHttpRequest" },
                credentials: "same-origin",
            });
            if (!response.ok) {
                const statusDetail = response.statusText
                    ? `HTTP ${response.status} ${response.statusText}`
                    : `HTTP ${response.status}`;
                const failedUrl = response.url ? ` at ${response.url}` : "";
                const redirectDetail = response.redirected ? " after a redirect" : "";
                throw new Error(`Unable to save the quality-control result (${statusDetail}${redirectDetail}${failedUrl}).`);
            }

            const html = await response.text();
            panel.innerHTML = html;
            panel.dispatchEvent(new CustomEvent("task:quality-control-updated", { bubbles: true }));
        } catch (error) {
            form.dataset.submitting = "false";
            if (submitButton) {
                submitButton.disabled = false;
                submitButton.textContent = originalLabel;
            }
            panel.removeAttribute("aria-busy");
            if (window.SiyanaStatusNotifications?.show) {
                window.SiyanaStatusNotifications.show(
                    error.message || "Unable to save the quality-control result. Please try again.",
                    "error"
                );
            } else {
                window.location.assign(window.location.href);
            }
            return;
        }

        panel.removeAttribute("aria-busy");
    });
})();
