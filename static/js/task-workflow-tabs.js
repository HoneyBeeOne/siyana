(() => {
    const navigation = document.querySelector("[data-task-workflow-tabs]");
    const panel = document.getElementById("task-tab-panel");
    if (!navigation || !panel) return;

    let activeRequest = null;

    const updateTabState = (tab) => {
        navigation.querySelectorAll("a").forEach((link) => {
            const selected = new URL(link.href).searchParams.get("tab") === tab;
            link.classList.toggle("is-active", selected);
            if (selected) {
                link.setAttribute("aria-current", "page");
            } else {
                link.removeAttribute("aria-current");
            }
        });
    };

    const loadTab = async (url, updateHistory = true) => {
        if (activeRequest) activeRequest.abort();
        const controller = new AbortController();
        activeRequest = controller;
        panel.setAttribute("aria-busy", "true");

        try {
            const response = await fetch(url, {
                headers: { "X-Requested-With": "XMLHttpRequest" },
                signal: controller.signal,
            });
            if (!response.ok) throw new Error("Unable to load task workflow tab.");

            const html = await response.text();
            panel.innerHTML = html;
            panel.dispatchEvent(new CustomEvent("task:tab-loaded", { bubbles: true }));

            const destination = new URL(url, window.location.href);
            const tab = destination.searchParams.get("tab") || "planning";
            updateTabState(tab);
            if (updateHistory) {
                window.history.pushState({ taskTab: tab }, "", destination);
            }
        } catch (error) {
            if (error.name !== "AbortError") {
                window.location.assign(url);
            }
        } finally {
            if (activeRequest === controller) {
                panel.removeAttribute("aria-busy");
                activeRequest = null;
            }
        }
    };

    navigation.addEventListener("click", (event) => {
        const link = event.target.closest("a");
        if (!link || event.defaultPrevented || event.button !== 0
            || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        const destination = new URL(link.href, window.location.href);
        if (destination.pathname !== window.location.pathname) {
            window.location.assign(destination.href);
            return;
        }
        if (destination.search === window.location.search) return;
        loadTab(destination.href);
    });

    window.addEventListener("popstate", () => {
        loadTab(window.location.href, false);
    });
})();
