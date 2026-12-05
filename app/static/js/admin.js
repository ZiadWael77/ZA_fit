(() => {
  "use strict";

  // Close flash alerts
  document.addEventListener("click", (event) => {
    const button = event.target.closest("[data-dismiss]");
    if (button) button.closest(".alert")?.remove();
  });

  // Confirmation dialogs + safe handling of the "Cancelled" status
  document.addEventListener("submit", (event) => {
    const form = event.target;

    const message = form.dataset.confirm;
    if (message && !window.confirm(message)) {
      event.preventDefault();
      return;
    }

    if (form.hasAttribute("data-status-form")) {
      const select = form.querySelector("select[name='status']");
      if (select.value === "Cancelled" && select.dataset.current !== "Cancelled") {
        const ok = window.confirm("سيتم إلغاء الطلب وإعادة كمياته إلى المخزون. هل تريد المتابعة؟");
        if (!ok) {
          event.preventDefault();
          select.value = select.dataset.current;
        }
      }
    }
  });

  // Status dropdowns in the orders table submit on change
  document.addEventListener("change", (event) => {
    const select = event.target;
    if (select.matches("select[data-autosubmit]") && select.value !== select.dataset.current) {
      select.form.requestSubmit();
    }
  });

  // Mobile sidebar toggle
  const toggle = document.getElementById("nav-toggle");
  const sidebar = document.getElementById("sidebar");
  if (toggle && sidebar) {
    toggle.addEventListener("click", () => {
      const open = sidebar.classList.toggle("is-open");
      toggle.setAttribute("aria-expanded", String(open));
    });
  }

  // Auto-hide success messages
  document.querySelectorAll(".alert--success").forEach((el) => {
    setTimeout(() => el.remove(), 6000);
  });
})();