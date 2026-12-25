(() => {
    const form = document.querySelector("[data-quotation-editor]");
    if (!form) return;

    const totals = form.querySelector("[data-quotation-totals]");
    const money = (value) => {
        const number = Number.parseFloat(value);
        return Number.isFinite(number) ? number : 0;
    };
    const display = (selector, value) => {
        const target = totals.querySelector(selector);
        if (target) target.textContent = value.toFixed(2);
    };

    const updateTotals = () => {
        let subtotal = 0;
        let discount = 0;
        let tax = 0;
        let grandTotal = 0;
        form.querySelectorAll(".quotation-item-form").forEach((row) => {
            const deleted = row.querySelector('input[name$="-DELETE"]');
            if (deleted?.checked || row.hidden) return;
            const value = (name) => money(row.querySelector(`[name$="-${name}"]`)?.value);
            const gross = Math.round((value("quantity") * value("unit_price") + Number.EPSILON) * 100) / 100;
            const rowDiscount = value("discount_amount");
            const rowTax = value("tax_amount");
            subtotal += gross;
            discount += rowDiscount;
            tax += rowTax;
            grandTotal += gross - rowDiscount + rowTax;
        });
        display("[data-subtotal]", subtotal);
        display("[data-discount]", discount);
        display("[data-tax]", tax);
        display("[data-grand-total]", grandTotal);
    };

    form.addEventListener("input", (event) => {
        if (event.target.matches('input[name*="-quantity"], input[name*="-unit_price"], input[name*="-discount_amount"], input[name*="-tax_amount"]')) {
            updateTotals();
        }
    });

    form.addEventListener("click", (event) => {
        const button = event.target.closest("[data-remove-quotation-item]");
        if (!button) return;
        const row = button.closest(".quotation-item-form");
        const deleted = row?.querySelector('input[name$="-DELETE"]');
        if (!row || !deleted) return;
        deleted.checked = true;
        row.hidden = true;
        updateTotals();
    });

    updateTotals();
})();
