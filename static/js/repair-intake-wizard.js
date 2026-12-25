(() => {
    "use strict";

    const form = document.querySelector("[data-wizard]");
    if (!form) return;

    let currentStep = 1;

    // Opt-in diagnostics are controlled by the server-side environment setting.
    // Records state and event metadata only; customer names, phone numbers,
    // IMEIs and field values are deliberately excluded.
    const diagnosticsEnabled = form.dataset.diagnosticsEnabled === "true";
    const diagnosticsKey = "siyana-intake-diagnostics";
    const diagnosticEvents = (() => {
        if (!diagnosticsEnabled) return [];
        try { return JSON.parse(sessionStorage.getItem(diagnosticsKey) || "[]"); }
        catch (_) { return []; }
    })();
    function diagnosticSnapshot() {
        const status = form.querySelector("[data-device-picker-status]");
        const newFields = form.querySelector("[data-device-new]");
        const customerNameField = form.querySelector('[name="customer_name"]');
        const customerIdField = form.querySelector('[name="customer_id"]');
        const deviceChoiceGroup = form.querySelector('[data-choice-group="device"]');
        return {
            url: window.location.pathname,
            currentStep,
            customerIdPresent: Boolean(customerIdField?.value),
            customerNamePresent: Boolean(customerNameField?.value.trim()),
            customerNameDisabled: Boolean(customerNameField?.disabled),
            deviceChoice: deviceChoiceGroup?.dataset.selectedChoice || null,
            deviceStatusText: status?.textContent.trim() || null,
            deviceStatusHidden: status ? status.hidden : null,
            deviceNewFieldsHidden: newFields ? newFields.hidden : null,
            deviceModelPresent: Boolean(form.querySelector('[name="device_model"]')?.value.trim()),
            deviceListHidden: form.querySelector("[data-device-list]")?.hidden ?? null,
            deviceAddHidden: form.querySelector("[data-device-add]")?.hidden ?? null
        };
    }
    function diagnosticLog(event, details = {}) {
        if (!diagnosticsEnabled) return;
        const entry = { at: new Date().toISOString(), event, details, state: diagnosticSnapshot() };
        diagnosticEvents.push(entry);
        if (diagnosticEvents.length > 150) diagnosticEvents.splice(0, diagnosticEvents.length - 150);
        try { sessionStorage.setItem(diagnosticsKey, JSON.stringify(diagnosticEvents)); } catch (_) {}
        if (diagnosticsEnabled) console.info("[Siyana intake]", entry);
    }
    if (diagnosticsEnabled) {
        window.SiyanaIntakeDiagnostics = {
            snapshot: diagnosticSnapshot,
            events: () => diagnosticEvents.slice(),
            clear: () => {
                diagnosticEvents.length = 0;
                try { sessionStorage.removeItem(diagnosticsKey); } catch (_) {}
            },
            export: () => JSON.stringify({ capturedAt: new Date().toISOString(), events: diagnosticEvents, current: diagnosticSnapshot() }, null, 2)
        };
        window.addEventListener("error", (event) => diagnosticLog("window.error", {
            message: event.message || "Unknown error",
            source: event.filename ? event.filename.split("/").pop() : null,
            line: event.lineno || null,
            column: event.colno || null
        }));
        window.addEventListener("unhandledrejection", (event) => diagnosticLog("unhandledrejection", {
            message: String(event.reason?.message || event.reason || "Unknown rejection")
        }));
        const panel = document.createElement("aside");
        panel.className = "intake-diagnostics";
        panel.style.cssText = "margin:0 0 16px;padding:12px 16px;border:1px solid #b7791f;border-radius:8px;background:#fffbeb;color:#422006;font:14px/1.5 sans-serif";
        const label = document.createElement("strong");
        label.textContent = "Development diagnostics enabled";
        const copy = document.createElement("button");
        copy.type = "button";
        copy.textContent = "Copy diagnostic report";
        copy.style.cssText = "margin-left:12px;padding:6px 10px;cursor:pointer";
        const hint = document.createElement("span");
        hint.style.marginLeft = "10px";
        hint.textContent = "Report excludes customer personal details.";
        copy.addEventListener("click", async () => {
            const report = window.SiyanaIntakeDiagnostics.export();
            try {
                await navigator.clipboard.writeText(report);
                hint.textContent = "Copied. Paste the report into this chat.";
            } catch (_) {
                const area = document.createElement("textarea");
                area.value = report;
                panel.append(area);
                area.select();
                document.execCommand("copy");
                area.remove();
                hint.textContent = "Copied. Paste the report into this chat.";
            }
        });
        panel.append(label, copy, hint);
        form.prepend(panel);
        diagnosticLog("diagnostics.enabled");
    }

    const panels = [...form.querySelectorAll("[data-step]")];
    const indicators = [...form.querySelectorAll("[data-indicator]")];
    const progressBar = form.querySelector("[data-progress-bar]");
    const progressCount = form.querySelector("[data-progress-count]");
    const backButton = form.querySelector("[data-back]");
    const nextButton = form.querySelector("[data-next]");
    const submitButton = form.querySelector("[data-submit]");
    const errorBox = form.querySelector("[data-wizard-error]");
    const totalSteps = panels.length;
    let tourIndex = -1;

    const field = (name) => form.querySelector('[name="' + name + '"]');
    const value = (name) => {
        const element = field(name);
        return element ? element.value.trim() : "";
    };
    const selectedText = (name) => {
        const element = field(name);
        if (!element || !element.value) return "";
        return element.options[element.selectedIndex]?.textContent.trim() || "";
    };
    const setReview = (selector, entries) => {
        const target = form.querySelector(selector);
        if (!target) return;
        target.replaceChildren();
        entries.forEach(([label, content]) => {
            const wrapper = document.createElement("div");
            const term = document.createElement("dt");
            const description = document.createElement("dd");
            term.textContent = label;
            description.textContent = content || "Not provided";
            wrapper.append(term, description);
            target.append(wrapper);
        });
    };

    let selectedCustomer = null;

    function buildReview() {
        const customer = selectedCustomer?.name || value("customer_name");
        const selectedDeviceCard = form.querySelector("[data-device-option].is-selected");
        const device = value("device_id")
            ? (selectedDeviceCard?.dataset.deviceLabel || selectedText("device_id") || "Registered device")
            : [value("manufacturer"), value("device_model")].filter(Boolean).join(" ");
        setReview("[data-review-customer]", [
            ["Customer", customer],
            ["Phone number", value("customer_phone_number")],
            ["Email", selectedCustomer?.email || value("customer_email")]
        ]);
        setReview("[data-review-device]", [
            ["Device", device], ["IMEI", value("imei")], ["Serial number", value("serial_number")],
            ["Color", value("color")], ["Storage", value("storage_capacity")]
        ]);
        const issue = form.querySelector("[data-review-issue]");
        if (issue) issue.textContent = value("customer_reported_issue");
    }

    function setChoice(type, choice) {
        const group = form.querySelector('[data-choice-group="' + type + '"]');
        if (!group) return;
        group.querySelectorAll("[data-choice]").forEach((button) => {
            const selected = button.dataset.choice === choice;
            button.classList.toggle("is-selected", selected);
            button.setAttribute("aria-pressed", String(selected));
        });
        const existing = form.querySelector("[data-" + type + "-existing]");
        const fresh = form.querySelector("[data-" + type + "-new]");
        if (existing) {
            existing.hidden = choice !== "existing";
            existing.querySelectorAll("input, select, textarea").forEach((control) => {
                control.disabled = choice !== "existing";
                if (choice !== "existing" && type !== "device") control.value = "";
            });
        }
        if (fresh) {
            fresh.hidden = choice !== "new";
            fresh.querySelectorAll("input, select, textarea").forEach((control) => {
                control.disabled = choice !== "new";
                if (choice !== "new" && type !== "device") control.value = "";
            });
        }
        if (choice) group.dataset.selectedChoice = choice;
        else delete group.dataset.selectedChoice;
        const requiredName = type === "customer" ? "customer_id" : "device_id";
        const requiredLabel = form.querySelector('label[for="' + field(requiredName)?.id + '"]');
        if (requiredLabel) requiredLabel.classList.toggle("is-required", choice === "existing");
        diagnosticLog("choice.changed", { group: type, choice: choice || null });
    }

    function choice(type) {
        return form.querySelector('[data-choice-group="' + type + '"]')?.dataset.selectedChoice || "";
    }

    function validateStep(step) {
        const errors = [];
        if (step === 1) {
            if (!value("customer_phone_number")) errors.push("Enter the customer's mobile number.");
            else if (value("customer_id")) {
                // The selected record was returned by the organization-scoped lookup.
            } else if (!value("customer_name")) {
                errors.push("No customer has been selected. Look up the number or add a new customer.");
            }
        }
        if (step === 2) {
            if (!choice("device")) errors.push("Choose whether this is an existing or new device.");
            else if (choice("device") === "existing") {
                if (!value("customer_id")) errors.push("Select the customer who owns this device.");
                if (!value("device_id")) errors.push("Choose a device from the list to continue.");
            } else if (!value("device_model")) {
                errors.push("Enter the device model.");
            }
        }
        if (step === 3 && !value("customer_reported_issue")) {
            errors.push("Describe the issue reported by the customer.");
        }
        return errors;
    }

    function showError(messages) {
        if (!errorBox) return;
        errorBox.replaceChildren();
        if (!messages.length) {
            errorBox.hidden = true;
            return;
        }
        const list = document.createElement("ul");
        messages.forEach((message) => {
            const item = document.createElement("li");
            item.textContent = message;
            list.append(item);
        });
        errorBox.append(list);
        errorBox.hidden = false;
        errorBox.scrollIntoView({ behavior: "smooth", block: "center" });
    }

    function render() {
        panels.forEach((panel) => { panel.hidden = Number(panel.dataset.step) !== currentStep; });
        if (progressBar) progressBar.style.width = (currentStep / totalSteps * 100) + "%";
        const progressTrack = form.querySelector("[role=progressbar]");
        if (progressTrack) progressTrack.setAttribute("aria-valuenow", String(currentStep));
        if (progressCount) progressCount.textContent = "Step " + currentStep + " of " + totalSteps;
        const stepContext = form.querySelector("[data-step-context]");
        if (stepContext) stepContext.textContent = ["Customer details", "Device details", "Reported issue", "Final review"][currentStep - 1];
        // A customer being created in this intake has no database ID yet. In
        // that case the device step must go directly to new-device entry.
        if (currentStep === 2 && !value("customer_id") && value("customer_name")) {
            diagnosticLog("device.new_customer_fallback_applied");
            setChoice("device", "new");
            if (deviceList) deviceList.hidden = true;
            if (deviceAdd) deviceAdd.hidden = true;
            if (deviceBack) deviceBack.hidden = true;
            if (deviceStatus) {
                deviceStatus.textContent = "New customer: enter the device details below.";
                deviceStatus.hidden = false;
            }
        }
        backButton.hidden = currentStep === 1;
        nextButton.hidden = currentStep === totalSteps;
        submitButton.hidden = currentStep !== totalSteps;
        showError([]);
        if (currentStep === totalSteps) buildReview();
        diagnosticLog("wizard.render", { step: currentStep });
        const panel = panels[currentStep - 1];
        const heading = panel?.querySelector("h2");
        if (heading && tourIndex < 0) heading.setAttribute("tabindex", "-1"), heading.focus({ preventScroll: true });
        if (tourIndex < 0) {
            const firstControl = panel?.querySelector("input:not([type=hidden]):not(:disabled), select:not(:disabled), textarea:not(:disabled), button");
            if (firstControl) window.setTimeout(() => firstControl.focus({ preventScroll: true }), 80);
        }
    }

    // Customer identification starts with a mobile-number lookup.
    const customerLookup = form.querySelector("[data-customer-lookup]");
    const customerPhone = field("customer_phone_number");
    const customerId = field("customer_id");
    const customerName = field("customer_name");
    const customerEmail = field("customer_email");
    const customerStatus = form.querySelector("[data-customer-status]");
    const customerMatches = form.querySelector("[data-customer-matches]");
    const customerSelected = form.querySelector("[data-customer-selected]");
    const customerSelectedDetails = form.querySelector("[data-customer-selected-details]");
    const customerNotFound = form.querySelector("[data-customer-not-found]");
    const customerNew = form.querySelector("[data-customer-new]");
    let lookupTimer = null;
    let lookupSequence = 0;

    function setCustomerNewMode(enabled) {
        customerNew.hidden = !enabled;
        customerNew.querySelectorAll("input, select, textarea").forEach((control) => {
            control.disabled = !enabled;
        });
        if (!enabled) {
            if (customerName) customerName.value = "";
            if (customerEmail) customerEmail.value = "";
        }
    }

    function clearCustomerResult() {
        selectedCustomer = null;
        if (customerId) customerId.value = "";
        customerMatches.hidden = true;
        customerMatches.replaceChildren();
        customerSelected.hidden = true;
        customerNotFound.hidden = true;
        setCustomerNewMode(false);
        resetDevicePicker();
    }

    function chooseCustomer(customer) {
        diagnosticLog("customer.selected_existing", { customerIdPresent: Boolean(customer?.id) });
        selectedCustomer = customer;
        customerId.value = String(customer.id);
        customerSelectedDetails.replaceChildren();
        const name = document.createElement("strong");
        name.textContent = customer.name;
        const phone = document.createElement("span");
        phone.textContent = customer.phone_number;
        customerSelectedDetails.append(name, phone);
        if (customer.email) {
            const email = document.createElement("span");
            email.textContent = customer.email;
            customerSelectedDetails.append(email);
        }
        customerMatches.hidden = true;
        customerNotFound.hidden = true;
        customerSelected.hidden = false;
        setCustomerNewMode(false);
        if (customerStatus) customerStatus.hidden = true;
        loadCustomerDevices(customer.id);
    }

    function renderCustomerMatches(matches) {
        customerMatches.replaceChildren();
        customerMatches.hidden = true;
        customerSelected.hidden = true;
        customerNotFound.hidden = true;
        if (matches.length === 1) {
            chooseCustomer(matches[0]);
            return;
        }
        if (matches.length > 1) {
            if (customerStatus) {
                customerStatus.textContent = "More than one customer uses this mobile number. Select the correct record.";
                customerStatus.hidden = false;
            }
            matches.forEach((customer) => {
                const button = document.createElement("button");
                button.type = "button";
                button.className = "customer-match-option";
                const name = document.createElement("strong");
                name.textContent = customer.name;
                const detail = document.createElement("span");
                detail.textContent = [customer.phone_number, customer.email].filter(Boolean).join(" · ");
                button.append(name, detail);
                button.addEventListener("click", () => chooseCustomer(customer));
                customerMatches.append(button);
            });
            customerMatches.hidden = false;
            return;
        }
        if (customerStatus) customerStatus.hidden = true;
        customerNotFound.hidden = false;
    }

    async function lookupCustomer() {
        if (!customerLookup || !customerPhone) return;
        const phone = customerPhone.value.trim();
        const digits = phone.replace(/\D/g, "");
        clearCustomerResult();
        if (digits.length < 6) {
            if (customerStatus) customerStatus.hidden = true;
            return;
        }
        const sequence = ++lookupSequence;
        if (customerStatus) {
            customerStatus.textContent = "Checking for an existing customer…";
            customerStatus.hidden = false;
        }
        try {
            const url = new URL(customerLookup.dataset.lookupUrl, window.location.origin);
            url.searchParams.set("phone", phone);
            const response = await fetch(url, { headers: { "X-Requested-With": "XMLHttpRequest" } });
            if (!response.ok) throw new Error("Customer lookup failed");
            const data = await response.json();
            if (sequence !== lookupSequence || customerPhone.value.trim() !== phone) return;
            diagnosticLog("customer.lookup_succeeded", { matchCount: Array.isArray(data.matches) ? data.matches.length : 0 });
            renderCustomerMatches(data.matches || []);
        } catch (error) {
            diagnosticLog("customer.lookup_failed", { message: String(error?.message || error) });
            if (sequence !== lookupSequence) return;
            if (customerStatus) {
                customerStatus.textContent = "We couldn't check this number. Please try again.";
                customerStatus.hidden = false;
            }
        }
    }

    if (customerLookup) {
        customerPhone.addEventListener("input", () => {
            window.clearTimeout(lookupTimer);
            lookupSequence += 1;
            clearCustomerResult();
            if (customerStatus) customerStatus.hidden = true;
            lookupTimer = window.setTimeout(lookupCustomer, 450);
        });
        form.querySelector("[data-customer-create]").addEventListener("click", () => {
            diagnosticLog("customer.create_new_clicked");
            customerNotFound.hidden = true;
            setCustomerNewMode(true);
            resetDevicePicker();
            setChoice("device", "new");
            deviceStatus.textContent = "New customer: enter the device details below.";
            deviceStatus.hidden = false;
            customerName.focus();
        });
        form.querySelector("[data-customer-change]").addEventListener("click", () => {
            clearCustomerResult();
            customerPhone.focus();
            customerPhone.select();
        });
        // Re-run lookup after a server-side validation response, if a phone was retained.
        setCustomerNewMode(Boolean(customerName?.value));
        if (customerName?.value) customerNotFound.hidden = true;
        else if (customerPhone.value.trim()) window.setTimeout(lookupCustomer, 0);
    }

    // A returning customer sees only their own devices; a first-time customer
    // goes straight to device registration. One repair order receives one device.
    const devicePicker = form.querySelector("[data-device-picker]");
    const deviceList = form.querySelector("[data-device-list]");
    const deviceStatus = form.querySelector("[data-device-picker-status]");
    const deviceAdd = form.querySelector("[data-device-add]");
    const deviceBack = form.querySelector("[data-device-back]");
    const deviceId = field("device_id");
    let deviceLookupSequence = 0;
    let registeredDevices = [];

    function resetDevicePicker() {
        diagnosticLog("device.picker_reset");
        deviceLookupSequence += 1;
        registeredDevices = [];
        if (deviceId) deviceId.value = "";
        ["manufacturer", "device_model", "imei", "serial_number", "color", "storage_capacity"].forEach((name) => {
            const control = field(name);
            if (control) control.value = "";
        });
        if (deviceList) {
            deviceList.replaceChildren();
            deviceList.hidden = true;
        }
        if (deviceStatus) {
            deviceStatus.textContent = "Identify the customer first to see their registered devices.";
            deviceStatus.hidden = false;
        }
        if (deviceAdd) deviceAdd.hidden = true;
        if (deviceBack) deviceBack.hidden = true;
        setChoice("device", "");
    }

    function renderDeviceOptions(devices) {
        diagnosticLog("device.options_rendered", { deviceCount: devices.length });
        registeredDevices = devices;
        const previouslySelectedId = deviceId.value;
        const hasNewDeviceDetails = ["manufacturer", "device_model", "imei", "serial_number", "color", "storage_capacity"]
            .some((name) => value(name));
        deviceList.replaceChildren();
        deviceId.value = "";
        if (!devices.length) {
            deviceList.hidden = true;
            deviceStatus.textContent = "This customer doesn't have any registered devices yet. Add the device details below.";
            deviceStatus.hidden = false;
            deviceAdd.hidden = true;
            deviceBack.hidden = true;
            setChoice("device", "new");
            return;
        }

        deviceStatus.textContent = "Select the device being received. You can add another device if it isn't listed.";
        deviceStatus.hidden = false;
        devices.forEach((device) => {
            const button = document.createElement("button");
            button.type = "button";
            button.className = "device-option";
            button.dataset.deviceOption = "";
            button.dataset.deviceId = String(device.id);
            button.dataset.deviceLabel = device.label;
            button.setAttribute("aria-pressed", "false");
            const title = document.createElement("strong");
            title.textContent = device.label;
            const details = [device.color, device.storage_capacity,
                device.imei_suffix ? "IMEI ending " + device.imei_suffix : ""].filter(Boolean).join(" · ");
            const meta = document.createElement("span");
            meta.textContent = details || "Registered to this customer";
            const marker = document.createElement("span");
            marker.className = "device-option-marker";
            marker.setAttribute("aria-hidden", "true");
            button.append(title, meta, marker);
            button.addEventListener("click", () => {
                deviceList.querySelectorAll("[data-device-option]").forEach((option) => {
                    const selected = option === button;
                    option.classList.toggle("is-selected", selected);
                    option.setAttribute("aria-pressed", String(selected));
                });
                deviceId.value = String(device.id);
                setChoice("device", "existing");
                deviceAdd.hidden = false;
                deviceBack.hidden = true;
            });
            deviceList.append(button);
        });
        deviceList.hidden = hasNewDeviceDetails;
        deviceAdd.hidden = hasNewDeviceDetails;
        deviceBack.hidden = !hasNewDeviceDetails;
        setChoice("device", hasNewDeviceDetails ? "new" : "existing");
        if (previouslySelectedId) {
            const previousOption = [...deviceList.querySelectorAll("[data-device-option]")]
                .find((option) => option.dataset.deviceId === previouslySelectedId);
            previousOption?.click();
        }
    }

    async function loadCustomerDevices(customerPk) {
        if (!devicePicker) return;
        const sequence = ++deviceLookupSequence;
        diagnosticLog("device.lookup_started", { customerIdPresent: Boolean(customerPk) });
        deviceList.hidden = true;
        deviceAdd.hidden = true;
        deviceBack.hidden = true;
        deviceStatus.textContent = "Loading this customer's registered devices…";
        deviceStatus.hidden = false;
        try {
            const url = new URL(devicePicker.dataset.devicesUrl, window.location.origin);
            url.searchParams.set("customer_id", customerPk);
            const response = await fetch(url, { headers: { "X-Requested-With": "XMLHttpRequest" } });
            if (!response.ok) throw new Error("Device lookup failed");
            const data = await response.json();
            if (sequence !== deviceLookupSequence || customerId.value !== String(customerPk)) return;
            diagnosticLog("device.lookup_succeeded", { deviceCount: Array.isArray(data.devices) ? data.devices.length : 0 });
            renderDeviceOptions(data.devices || []);
        } catch (error) {
            diagnosticLog("device.lookup_failed", { message: String(error?.message || error) });
            if (sequence !== deviceLookupSequence) return;
            deviceStatus.textContent = "We couldn't load this customer's devices. Please try again or register a new device.";
            deviceStatus.hidden = false;
            deviceAdd.hidden = false;
            setChoice("device", "new");
        }
    }

    if (deviceAdd) {
        deviceAdd.addEventListener("click", () => {
            if (deviceId) deviceId.value = "";
            deviceList.querySelectorAll("[data-device-option]").forEach((option) => {
                option.classList.remove("is-selected");
                option.setAttribute("aria-pressed", "false");
            });
            deviceList.hidden = true;
            deviceStatus.textContent = "Enter the details of the new device below.";
            deviceAdd.hidden = true;
            deviceBack.hidden = registeredDevices.length === 0;
            setChoice("device", "new");
            field("device_model")?.focus();
        });
        deviceBack.addEventListener("click", () => {
            deviceList.hidden = false;
            deviceStatus.textContent = "Select one device for this repair order.";
            deviceAdd.hidden = false;
            deviceBack.hidden = true;
            setChoice("device", "existing");
            const selected = registeredDevices.find((device) => String(device.id) === deviceId.value);
            if (!selected) deviceList.querySelector("[data-device-option]")?.focus();
        });
    }

    if (deviceId?.value) {
        setChoice("device", "existing");
    } else if (value("device_model") || value("manufacturer") || value("imei") || value("serial_number")) {
        setChoice("device", "new");
    } else {
        setChoice("device", "");
    }

    form.querySelectorAll(".form-field").forEach((wrapper) => {
        const control = wrapper.querySelector("input, select, textarea");
        const label = wrapper.querySelector("label");
        if (control?.required && label) label.classList.add("is-required");
    });
    ["customer_phone_number", "customer_name", "device_model", "customer_reported_issue"].forEach((name) => {
        const control = field(name);
        const label = control && form.querySelector('label[for="' + control.id + '"]');
        if (label) label.classList.add("is-required");
    });
    form.addEventListener("focusin", (event) => {
        const wrapper = event.target.closest(".form-field");
        if (wrapper) wrapper.classList.add("is-focused");
    });
    form.addEventListener("focusout", (event) => {
        const wrapper = event.target.closest(".form-field");
        if (wrapper && !wrapper.contains(event.relatedTarget)) wrapper.classList.remove("is-focused");
    });

    nextButton.addEventListener("click", () => {
        const errors = validateStep(currentStep);
        if (errors.length) { showError(errors); return; }
        currentStep = Math.min(totalSteps, currentStep + 1);
        render();
        window.scrollTo({ top: 0, behavior: "smooth" });
    });
    backButton.addEventListener("click", () => {
        currentStep = Math.max(1, currentStep - 1);
        render();
        window.scrollTo({ top: 0, behavior: "smooth" });
    });
    form.querySelectorAll("[data-edit-step]").forEach((button) => {
        button.addEventListener("click", () => {
            currentStep = Number(button.dataset.editStep);
            render();
            window.scrollTo({ top: 0, behavior: "smooth" });
        });
    });
    form.addEventListener("submit", (event) => {
        const errors = [1, 2, 3].flatMap(validateStep);
        if (errors.length) {
            event.preventDefault();
            const firstInvalid = [1, 2, 3].find((step) => validateStep(step).length);
            currentStep = firstInvalid;
            render();
            showError(errors);
            window.scrollTo({ top: 0, behavior: "smooth" });
        }
    });

    // A first-visit product tour that can be replayed or dismissed at any time.
    const tour = form.querySelector("[data-guided-tour]");
    const tourCard = form.querySelector(".guided-tour-card");
    const tourTitle = form.querySelector("[data-tour-title]");
    const tourCopy = form.querySelector("[data-tour-copy]");
    const tourCounter = form.querySelector("[data-tour-counter]");
    const tourNext = form.querySelector("[data-tour-next]");
    const tourBack = form.querySelector("[data-tour-back]");
    const tourSteps = [
        { step: 1, target: "customer-phone-field", title: "Enter the mobile number", copy: "Siyana checks this number against customers already registered with your organization. If there is no match, you can add a new customer." },
        { step: 2, target: "device-choice", title: "Choose the customer's device", copy: "Select one of the customer's registered devices, or add a new device if it is not listed. A repair order is created for one device at a time." },
        { step: 2, target: "device-new-fields", title: "Identify the device", copy: "The device model is required. Add details such as IMEI, serial number, color, and storage when available." },
        { step: 3, target: "issue-field", title: "Record the customer's concern", copy: "Write what the customer says is wrong. Do not diagnose the device here; technical inspection comes later." },
        { step: 4, target: "review-step-heading", title: "Review before creating", copy: "Check the customer, device, and reported issue. You can edit any section before creating the repair order." }
    ];

    function closeTour(completed = false) {
        if (tourIndex < 0) return;
        tourIndex = -1;
        tour.hidden = true;
        form.querySelectorAll(".tour-highlight").forEach((element) => element.classList.remove("tour-highlight"));
        try {
            localStorage.setItem("siyana-intake-tour-seen", completed ? "completed" : "dismissed");
        } catch (_) { /* storage may be unavailable */ }
        const launch = form.querySelector("[data-tour-launch]");
        if (launch) launch.focus();
    }

    function showTourStep() {
        const item = tourSteps[tourIndex];
        currentStep = item.step;
        render();
        form.querySelectorAll(".tour-highlight").forEach((element) => element.classList.remove("tour-highlight"));
        let target = form.querySelector('[data-tour-target="' + item.target + '"]') || (item.target === "customer-lookup" ? customerLookup : null);
        if (target?.hidden) {
            const fallback = item.target.startsWith("customer-") ? "customer-lookup"
                : item.target.startsWith("device-") ? "device-choice" : item.target;
            target = form.querySelector('[data-tour-target="' + fallback + '"]');
        }
        if (!target) return;
        target.classList.add("tour-highlight");
        tour.hidden = false;
        tourTitle.textContent = item.title;
        tourCopy.textContent = item.copy;
        tourCounter.textContent = "GUIDE " + (tourIndex + 1) + " OF " + tourSteps.length;
        tourBack.hidden = tourIndex === 0;
        tourNext.innerHTML = tourIndex === tourSteps.length - 1 ? "Finish <span>✓</span>" : "Next <span>→</span>";
        target.scrollIntoView({ behavior: "smooth", block: "center" });
        window.setTimeout(() => {
            const rect = target.getBoundingClientRect();
            const cardRect = tourCard.getBoundingClientRect();
            const left = Math.max(16, Math.min(window.innerWidth - cardRect.width - 16, rect.left + rect.width / 2 - cardRect.width / 2));
            const below = rect.bottom + 16;
            const top = below + cardRect.height < window.innerHeight - 12
                ? below
                : Math.max(12, rect.top - cardRect.height - 16);
            tourCard.classList.toggle("is-above", top < rect.top);
            tourCard.style.left = left + "px";
            tourCard.style.top = top + "px";
        }, 120);
    }

    function startTour() {
        tourIndex = 0;
        showTourStep();
    }
    form.querySelector("[data-tour-launch]").addEventListener("click", startTour);
    tourNext.addEventListener("click", () => {
        if (tourIndex === tourSteps.length - 1) { closeTour(true); return; }
        tourIndex += 1;
        showTourStep();
    });
    tourBack.addEventListener("click", () => {
        if (tourIndex > 0) { tourIndex -= 1; showTourStep(); }
    });
    form.querySelectorAll("[data-tour-close], [data-tour-skip], [data-tour-backdrop]").forEach((button) => {
        button.addEventListener("click", () => closeTour(false));
    });

    render();
    // Guidance is deliberately opt-in: never interrupt the user's first task.
})();