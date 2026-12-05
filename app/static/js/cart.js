(() => {
  "use strict";

  const STORAGE_KEY = "zafit_cart_v1";
  const body = document.body;
  const staticBase = body.dataset.staticBase || "/static/";
  const maxQty = Number(body.dataset.maxQty) || 10;
  const validateUrl = body.dataset.apiValidate;
  const csrfToken = document.querySelector('meta[name="csrf-token"]')?.content || "";

  const money = (value) =>
    `${Number(value).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })} ج.م`;

  /* ---------------- storage (only variantId + qty are stored) ---------------- */
  function read() {
    try {
      const raw = JSON.parse(localStorage.getItem(STORAGE_KEY) || "[]");
      if (!Array.isArray(raw)) return [];
      return raw
        .filter((i) => Number.isInteger(i.variantId) && Number.isInteger(i.qty) && i.qty > 0)
        .slice(0, 50);
    } catch (_) {
      return [];
    }
  }

  function write(items) {
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(items)); } catch (_) { /* private mode */ }
    document.dispatchEvent(new CustomEvent("cart:changed"));
  }

  const Cart = {
    money,
    items: read,
    count: () => read().reduce((sum, i) => sum + i.qty, 0),
    qtyOf: (variantId) => read().find((i) => i.variantId === variantId)?.qty || 0,
    imageUrl: (relative) => (relative ? staticBase + relative : null),

    add(variantId, qty, stock) {
      const limit = Math.min(stock, maxQty);
      const current = Cart.qtyOf(variantId);
      if (current + qty > limit) {
        return {
          ok: false,
          message: current >= limit
            ? "وصلت إلى الحد الأقصى المتاح من هذا المنتج في سلتك."
            : `يمكنك إضافة ${limit - current} قطعة فقط من هذا المنتج.`,
        };
      }
      const items = read();
      const line = items.find((i) => i.variantId === variantId);
      if (line) line.qty += qty; else items.push({ variantId, qty });
      write(items);
      return { ok: true };
    },

    setQty(variantId, qty) {
      const items = read()
        .map((i) => (i.variantId === variantId ? { ...i, qty } : i))
        .filter((i) => i.qty > 0);
      write(items);
    },

    remove: (variantId) => write(read().filter((i) => i.variantId !== variantId)),
    clear: () => write([]),

    /** Ask the server about live price/stock. */
    async validate() {
      const items = read().map((i) => ({ variant_id: i.variantId, quantity: i.qty }));
      if (!items.length) return { items: [], subtotal: "0.00" };
      const response = await fetch(validateUrl, {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-CSRF-Token": csrfToken },
        body: JSON.stringify({ items }),
      });
      if (!response.ok) throw new Error("validate failed");
      return response.json();
    },

    /** Validate, then rewrite localStorage with the quantities the server allows. */
    async sync() {
      const result = await Cart.validate();
      const next = [];
      const notes = new Set();
      result.items.forEach((line) => {
        if (line.quantity > 0) next.push({ variantId: line.variant_id, qty: line.quantity });
        if (line.message) notes.add(line.message);
      });
      const current = JSON.stringify(read());
      if (JSON.stringify(next) !== current) write(next);
      return { result, notes: [...notes] };
    },

    updateBadge() {
      const total = Cart.count();
      document.querySelectorAll("[data-cart-count]").forEach((badge) => {
        badge.textContent = String(total);
        badge.hidden = total === 0;
      });
    },
  };
  window.Cart = Cart;

  document.addEventListener("cart:changed", Cart.updateBadge);
  window.addEventListener("storage", (event) => { if (event.key === STORAGE_KEY) Cart.updateBadge(); });
  Cart.updateBadge();

  /* ---------------- tiny DOM helper (uses textContent, never innerHTML) ---------------- */
  function el(tag, props = {}, children = []) {
    const node = document.createElement(tag);
    Object.entries(props).forEach(([key, value]) => {
      if (key === "class") node.className = value;
      else if (key === "text") node.textContent = value;
      else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
      else node.setAttribute(key, value);
    });
    [].concat(children).forEach((child) => child && node.append(child));
    return node;
  }

  const renderNotes = (container, notes) => {
    container.replaceChildren(...notes.map((text) => el("div", { class: "alert alert--warning", text })));
  };

  const thumb = (line) => {
    const src = Cart.imageUrl(line.image_url);
    return src
      ? el("img", { class: "line-thumb", src, alt: "", loading: "lazy" })
      : el("span", { class: "line-thumb img-placeholder", "aria-hidden": "true", text: "🏋️" });
  };

  const variantMeta = (line) =>
    el("p", { class: "muted small" }, [
      el("span", { class: "swatch-dot swatch-dot--inline", style: `--swatch: ${line.color_hex}` }),
      ` ${line.color_name} · ${line.size}`,
    ]);

  /* ---------------- cart page ---------------- */
  async function initCartPage() {
    const root = document.getElementById("cart-root");
    const notesBox = document.getElementById("cart-notes");

    async function render() {
      let data;
      try {
        data = await Cart.sync();
      } catch (_) {
        root.replaceChildren(
          el("div", {}, [
            el("p", { class: "alert alert--error", text: "تعذر تحميل السلة. تحقق من اتصالك بالإنترنت." }),
            el("button", { class: "btn btn--outline", type: "button", text: "إعادة المحاولة", onclick: render }),
          ])
        );
        root.setAttribute("aria-busy", "false");
        return;
      }
      root.setAttribute("aria-busy", "false");
      renderNotes(notesBox, data.notes);

      const lines = data.result.items.filter((l) => l.quantity > 0);
      if (!lines.length) {
        root.className = "";
        root.replaceChildren(
          el("div", { class: "empty" }, [
            el("p", { text: "سلتك فارغة حالياً." }),
            el("a", { class: "btn btn--primary", href: "/#products", text: "ابدأ التسوق" }),
          ])
        );
        return;
      }

      root.className = "cart-layout";
      const list = el("div", { class: "cart-lines card" }, lines.map(buildLine));
      const summary = el("aside", { class: "card summary" }, [
        el("h2", { text: "ملخص السلة" }),
        el("dl", { class: "totals" }, [
          el("dt", { text: "المجموع الفرعي" }),
          el("dd", { text: money(data.result.subtotal) }),
        ]),
        el("p", { class: "muted small", text: "يتم احتساب الشحن حسب المحافظة في الخطوة التالية." }),
        el("a", { class: "btn btn--primary btn--lg btn--block", href: "/checkout", text: "إتمام الطلب" }),
      ]);
      root.replaceChildren(list, summary);
    }

    function buildLine(line) {
      const change = (qty) => { Cart.setQty(line.variant_id, qty); render(); };
      return el("article", { class: "cart-line" }, [
        thumb(line),
        el("div", { class: "cart-line__info" }, [
          el("a", { href: `/product/${line.product_id}`, class: "cart-line__name", text: line.product_name }),
          variantMeta(line),
          el("p", { class: "muted small", text: `${money(line.unit_price)} للقطعة` }),
          el("div", { class: "qty qty--sm" }, [
            el("button", { type: "button", "aria-label": "إنقاص", text: "−", onclick: () => change(line.quantity - 1) }),
            el("span", { class: "qty__value", text: String(line.quantity) }),
            el("button", {
              type: "button", "aria-label": "زيادة", text: "+",
              ...(line.quantity >= line.max_qty ? { disabled: "" } : {}),
              onclick: () => change(line.quantity + 1),
            }),
          ]),
        ]),
        el("div", { class: "cart-line__side" }, [
          el("strong", { text: money(line.line_total) }),
          el("button", { type: "button", class: "link-danger", text: "حذف", onclick: () => change(0) }),
        ]),
      ]);
    }

    render();
  }

  /* ---------------- checkout page ---------------- */
  async function initCheckoutPage() {
    const layout = document.getElementById("checkout-layout");
    const emptyBox = document.getElementById("checkout-empty");
    const notesBox = document.getElementById("checkout-notes");
    const form = document.getElementById("checkout-form");
    const govSelect = document.getElementById("governorate");
    const linesBox = document.getElementById("summary-lines");
    const subtotalEl = document.getElementById("summary-subtotal");
    const shippingEl = document.getElementById("summary-shipping");
    const totalEl = document.getElementById("summary-total");
    const submitBtn = document.getElementById("submit-order");
    let subtotal = 0;

    function updateTotals() {
      const cost = Number(govSelect.selectedOptions[0]?.dataset.cost);
      const hasShipping = Number.isFinite(cost) && govSelect.value !== "";
      subtotalEl.textContent = money(subtotal);
      shippingEl.textContent = hasShipping ? money(cost) : "اختر المحافظة";
      totalEl.textContent = hasShipping ? money((Math.round(subtotal * 100) + cost * 100) / 100) : money(subtotal);
    }

    function updatePaymentPanels() {
      const selected = form.querySelector('input[name="payment_method"]:checked')?.value;
      form.querySelectorAll("[data-payment-panel]").forEach((panel) => {
        panel.hidden = panel.dataset.paymentPanel !== selected;
      });
    }

    let data;
    try {
      data = await Cart.sync();
    } catch (_) {
      renderNotes(notesBox, ["تعذر التحقق من السلة الآن. حاول مرة أخرى."]);
      return;
    }
    renderNotes(notesBox, data.notes);

    const lines = data.result.items.filter((l) => l.quantity > 0);
    if (!lines.length) { emptyBox.hidden = false; return; }

    layout.hidden = false;
    subtotal = Number(data.result.subtotal);
    linesBox.replaceChildren(
      ...lines.map((line) =>
        el("div", { class: "summary-line" }, [
          thumb(line),
          el("div", {}, [
            el("p", { text: line.product_name }),
            variantMeta(line),
            el("p", { class: "muted small", text: `${line.quantity} × ${money(line.unit_price)}` }),
          ]),
          el("strong", { text: money(line.line_total) }),
        ])
      )
    );

    govSelect.addEventListener("change", updateTotals);
    form.querySelectorAll('input[name="payment_method"]').forEach((r) => r.addEventListener("change", updatePaymentPanels));
    if (!form.querySelector('input[name="payment_method"]:checked')) {
      form.querySelector('input[name="payment_method"]').checked = true;
    }
    updatePaymentPanels();
    updateTotals();

    form.addEventListener("submit", () => {
      form.querySelector("#cart-json").value = JSON.stringify(
        Cart.items().map((i) => ({ variant_id: i.variantId, quantity: i.qty }))
      );
      setTimeout(() => { submitBtn.disabled = true; submitBtn.textContent = "جارٍ إرسال الطلب…"; }, 0);
    });
    window.addEventListener("pageshow", (event) => { if (event.persisted) submitBtn.disabled = false; });
  }

  /* ---------------- confirmation page: empty the cart once ---------------- */
  function initConfirmationPage() {
    const orderId = document.querySelector("[data-order-id]")?.dataset.orderId;
    const flag = `zafit_cleared_${orderId}`;
    if (orderId && !sessionStorage.getItem(flag)) {
      Cart.clear();
      try { sessionStorage.setItem(flag, "1"); } catch (_) { /* ignore */ }
    }
  }

  const page = body.dataset.page;
  if (page === "cart") initCartPage();
  else if (page === "checkout") initCheckoutPage();
  else if (page === "confirmation") initConfirmationPage();
})();