(function () {
    "use strict";

    document.addEventListener("submit", async function (event) {
        const form = event.target.closest("form[data-dynamic-authorization-form]");
        if (!form) return;

        event.preventDefault();
        const section = form.closest("#customer-authorization-section");
        if (!section || form.dataset.submitting === "true") return;

        const submitButton = form.querySelector('button[type="submit"]');
        const originalButtonText = submitButton ? submitButton.textContent : "";
        form.dataset.submitting = "true";
        section.setAttribute("aria-busy", "true");
        if (submitButton) {
            submitButton.disabled = true;
            submitButton.textContent = "Saving…";
        }

        try {
            const response = await fetch(form.action, {
                method: "POST",
                body: new FormData(form),
                credentials: "same-origin",
                headers: { "X-Requested-With": "XMLHttpRequest" }
            });
            if (!response.ok) throw new Error("The request could not be completed.");

            const html = await response.text();
            const parsed = new DOMParser().parseFromString(html, "text/html");
            const updatedSection = parsed.querySelector("#customer-authorization-section");
            if (!updatedSection) throw new Error("The updated authorization section was not returned.");

            section.replaceWith(updatedSection);
        } catch (error) {
            section.removeAttribute("aria-busy");
            form.dataset.submitting = "false";
            if (submitButton) {
                submitButton.disabled = false;
                submitButton.textContent = originalButtonText;
            }
            let feedback = section.querySelector("[data-authorization-feedback]");
            if (!feedback) {
                feedback = document.createElement("div");
                feedback.className = "task-feedback";
                feedback.dataset.authorizationFeedback = "";
                feedback.setAttribute("aria-live", "polite");
                section.querySelector(".authorization-submit-row")?.append(feedback);
            }
            feedback.innerHTML = '<div class="alert alert-error" role="alert"><span class="alert-icon" aria-hidden="true">!</span><span>We could not update this section. Please try again.</span></div>';
        }
    });
})();