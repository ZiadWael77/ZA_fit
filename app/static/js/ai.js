(() => {
  "use strict";

  const body = document.body;
  const compareUrl = body.dataset.apiAiCompare;
  const assistantUrl = body.dataset.apiAiAssistant;
  const csrfToken = document.querySelector('meta[name="csrf-token"]')?.content || "";
  const toast = (message) => window.showToast?.(message);

  const COMPARE_KEY = "zafit_compare_v1";
  const CHAT_KEY = "zafit_ai_chat_v1";
  const MAX_COMPARE = 3;
  const STARTERS = [
    "عايز أجهز جيم منزلي بميزانية متوسطة",
    "إيه أفضل لبس للجري في الصيف؟",
    "مبتدئ ومحتاج أبدأ تمرين",
    "إيه أنسب معدات لبناء العضلات؟",
  ];

  /* ---------------- helpers ---------------- */
  const money = (value) =>
    `${Number(value).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })} ج.م`;

  function el(tag, props = {}, children = []) {
    const node = document.createElement(tag);
    Object.entries(props).forEach(([key, value]) => {
      if (value === false || value == null) return;
      if (key === "class") node.className = value;
      else if (key === "text") node.textContent = value;
      else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
      else node.setAttribute(key, value === true ? "" : value);
    });
    [].concat(children).forEach((child) => child && node.append(child));
    return node;
  }

  const storage = {
    read(key, fallback) {
      try { const raw = sessionStorage.getItem(key); return raw ? JSON.parse(raw) : fallback; } catch (_) { return fallback; }
    },
    write(key, value) {
      try { sessionStorage.setItem(key, JSON.stringify(value)); } catch (_) { /* ignore */ }
    },
  };

  async function postJson(url, payload) {
    const response = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-CSRF-Token": csrfToken },
      body: JSON.stringify(payload),
    });
    let data = null;
    try { data = await response.json(); } catch (_) { /* non-JSON error page */ }
    if (!response.ok || !data || data.ok === false) {
      throw new Error(
        data?.error || (response.status === 400 ? "انتهت صلاحية الصفحة، أعد تحميلها ثم حاول مرة أخرى." : "تعذر الاتصال بالخادم. حاول مرة أخرى.")
      );
    }
    return data;
  }

  const loadingBlock = (text) =>
    el("div", { class: "ai-loading" }, [el("span", { class: "spinner", "aria-hidden": "true" }), el("p", { text })]);

  /* =====================================================================
     Product comparison: floating bar + modal
     ===================================================================== */
  let compareItems = (storage.read(COMPARE_KEY, []) || [])
    .filter((i) => Number.isInteger(i?.id) && typeof i.name === "string")
    .slice(0, MAX_COMPARE);

  const bar = document.getElementById("compare-bar");
  const modal = document.getElementById("compare-modal");
  let lastFocus = null;
  let compareRun = 0;

  function saveCompare() {
    storage.write(COMPARE_KEY, compareItems);
    renderBar();
    syncCompareButtons();
  }

  function toggleCompare(item) {
    const index = compareItems.findIndex((i) => i.id === item.id);
    if (index >= 0) { compareItems.splice(index, 1); saveCompare(); return; }
    if (compareItems.length >= MAX_COMPARE) { toast("يمكنك مقارنة 3 منتجات كحد أقصى."); return; }
    compareItems.push(item);
    saveCompare();
    toast(compareItems.length < 2 ? "أُضيف للمقارنة، اختر منتجاً آخر على الأقل." : `أُضيف للمقارنة (${compareItems.length}/${MAX_COMPARE})`);
  }

  function syncCompareButtons() {
    document.querySelectorAll("[data-ai-compare]").forEach((button) => {
      button.dataset.label ||= button.textContent.trim();
      const added = compareItems.some((i) => i.id === Number(button.dataset.productId));
      button.classList.toggle("is-added", added);
      button.setAttribute("aria-pressed", String(added));
      button.textContent = added ? "✓ في المقارنة" : button.dataset.label;
    });
  }

  function renderBar() {
    if (!bar) return;
    bar.hidden = compareItems.length === 0;
    body.classList.toggle("has-compare-bar", compareItems.length > 0);
    if (!compareItems.length) return;

    const chips = compareItems.map((item) =>
      el("li", { class: "compare-chip" }, [
        item.image ? el("img", { src: item.image, alt: "" }) : el("span", { class: "compare-chip__ph", "aria-hidden": "true", text: "🏋️" }),
        el("span", { class: "compare-chip__name", text: item.name }),
        el("button", {
          type: "button", "aria-label": `إزالة ${item.name}`, text: "×",
          onclick: () => { compareItems = compareItems.filter((i) => i.id !== item.id); saveCompare(); },
        }),
      ])
    );
    const ready = compareItems.length >= 2;
    bar.replaceChildren(
      el("div", { class: "compare-bar__inner" }, [
        el("strong", { class: "compare-bar__title", text: "✨ المقارنة الذكية" }),
        el("ul", { class: "compare-bar__items" }, chips),
        !ready && el("span", { class: "compare-bar__hint", text: "أضف منتجاً آخر على الأقل" }),
        el("button", { type: "button", class: "btn btn--ai btn--sm", text: "قارن الآن", disabled: !ready, onclick: openCompare }),
        el("button", {
          type: "button", class: "compare-bar__clear", "aria-label": "مسح المقارنة", text: "مسح",
          onclick: () => { compareItems = []; saveCompare(); },
        }),
      ])
    );
  }

  function buildModalShell() {
    // Static markup only (no user data), so innerHTML is safe here.
    modal.innerHTML = `
      <div class="modal__backdrop" data-modal-close></div>
      <div class="modal__dialog" role="dialog" aria-modal="true" aria-labelledby="compare-title" tabindex="-1">
        <header class="modal__header">
          <h2 id="compare-title">✨ المقارنة الذكية</h2>
          <button type="button" class="modal__close" data-modal-close aria-label="إغلاق">×</button>
        </header>
        <div class="modal__body">
          <form class="compare-form" id="compare-form">
            <label class="field-inline">هدفك (اختياري)
              <input type="text" name="goal" maxlength="200" placeholder="مثال: بناء عضلات في البيت، أو جري لمسافات طويلة">
            </label>
            <label class="field-inline">مستواك
              <select name="level">
                <option value="">غير محدد</option>
                <option value="beginner">مبتدئ</option>
                <option value="intermediate">متوسط</option>
                <option value="advanced">محترف</option>
              </select>
            </label>
            <button type="submit" class="btn btn--primary">حدّث التوصية</button>
          </form>
          <div id="compare-result" aria-live="polite"></div>
        </div>
      </div>`;
    modal.querySelectorAll("[data-modal-close]").forEach((node) => node.addEventListener("click", closeCompare));
    modal.querySelector("#compare-form").addEventListener("submit", (event) => { event.preventDefault(); runCompare(); });
  }

  function openCompare() {
    if (compareItems.length < 2) { toast("اختر منتجين على الأقل للمقارنة."); return; }
    if (!modal.firstElementChild) buildModalShell();
    lastFocus = document.activeElement;
    modal.hidden = false;
    body.classList.add("modal-open");
    modal.querySelector(".modal__dialog").focus();
    runCompare();
  }

  function closeCompare() {
    compareRun += 1; // ignore any response still in flight
    modal.hidden = true;
    body.classList.remove("modal-open");
    lastFocus?.focus?.();
  }

  document.addEventListener("keydown", (event) => {
    if (modal.hidden) return;
    if (event.key === "Escape") { closeCompare(); return; }
    if (event.key === "Tab") { // keep focus inside the dialog
      const focusable = [...modal.querySelectorAll("button, input, select, a[href]")].filter((n) => !n.disabled);
      if (!focusable.length) return;
      const first = focusable[0];
      const last = focusable[focusable.length - 1];
      if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
      else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
    }
  });

  async function runCompare() {
    const run = ++compareRun;
    const form = modal.querySelector("#compare-form");
    const result = modal.querySelector("#compare-result");
    const submit = form.querySelector("button[type=submit]");
    result.replaceChildren(loadingBlock("جارٍ تحليل المنتجات… قد يستغرق ذلك بضع ثوانٍ"));
    submit.disabled = true;
    try {
      const data = await postJson(compareUrl, {
        product_ids: compareItems.map((i) => i.id),
        goal: form.elements.goal.value.trim(),
        level: form.elements.level.value,
      });
      if (run !== compareRun) return;
      result.replaceChildren(...renderComparison(data));
    } catch (error) {
      if (run !== compareRun) return;
      result.replaceChildren(el("div", { class: "degraded-note degraded-note--error", role: "alert", text: error.message }));
    } finally {
      if (run === compareRun) submit.disabled = false;
    }
  }

  function buildFactsTable(products) {
    const spec = (label) => (p) => p.specs.find((s) => s.label === label)?.value || "غير محدد";
    const rows = [
      ["السعر", (p) => el("strong", { text: money(p.price) })],
      ["القسم", (p) => p.category],
      ["الخامة", spec("الخامة")],
      ["الوزن", spec("الوزن")],
      ["مستوى الاستخدام", spec("مستوى الاستخدام")],
      ["الرياضة المستهدفة", spec("الرياضة المستهدفة")],
      ["الألوان المتاحة", (p) => el("div", { class: "swatches" }, p.colors.map((c) =>
        el("span", { class: "swatch-dot", style: `--swatch: ${c.hex}`, title: c.name }))) ],
      ["المقاسات المتاحة", (p) => p.sizes.join("، ") || "—"],
      ["التوفر", (p) => el("span", {
        class: `stock-pill ${!p.in_stock ? "is-out" : p.low_stock ? "is-low" : "is-ok"}`,
        text: !p.in_stock ? "غير متوفر" : p.low_stock ? "كمية محدودة" : "متوفر",
      })],
    ];

    const head = el("tr", {}, [
      el("th", { scope: "col", text: "" }),
      ...products.map((p) =>
        el("th", { scope: "col" }, [
          p.image ? el("img", { class: "compare-table__img", src: p.image, alt: "" }) : null,
          el("a", { href: p.url, text: p.name }),
        ])
      ),
    ]);
    const bodyRows = rows.map(([label, render]) =>
      el("tr", {}, [el("th", { scope: "row", text: label }), ...products.map((p) => el("td", {}, [render(p)]))])
    );
    return el("div", { class: "table-wrap" }, [
      el("table", { class: "compare-table" }, [el("thead", {}, [head]), el("tbody", {}, bodyRows)]),
    ]);
  }

  function renderComparison(data) {
    const nodes = [];
    if (data.degraded) {
      nodes.push(el("div", { class: "degraded-note", role: "status", text: `${data.note} عرضنا لك مقارنة مباشرة من بيانات المتجر.` }));
    }
    nodes.push(buildFactsTable(data.products));

    const analysis = data.analysis;
    const nameOf = (id) => data.products.find((p) => p.id === id)?.name || "";
    const parts = [];
    if (analysis.summary) parts.push(el("p", { class: "analysis__summary", text: analysis.summary }));
    if (analysis.key_differences.length) {
      parts.push(el("h3", { text: "أهم الفروقات" }));
      parts.push(el("ul", { class: "analysis__list" }, analysis.key_differences.map((t) => el("li", { text: t }))));
    }
    if (analysis.products.length) {
      parts.push(el("div", { class: "analysis__cols" }, analysis.products.map((row) =>
        el("section", { class: "pc-card" }, [
          el("h4", { text: nameOf(row.product_id) }),
          row.pros.length ? el("ul", { class: "pc-card__pros" }, row.pros.map((t) => el("li", { text: t }))) : null,
          row.cons.length ? el("ul", { class: "pc-card__cons" }, row.cons.map((t) => el("li", { text: t }))) : null,
        ])
      )));
    }
    const recommended = data.products.find((p) => p.id === analysis.recommended_product_id);
    if (recommended || analysis.recommendation_reason) {
      parts.push(el("div", { class: "reco" }, [
        recommended ? el("h3", { text: `✅ توصيتنا: ${recommended.name}` }) : el("h3", { text: "💡 ملاحظة" }),
        analysis.recommendation_reason ? el("p", { text: analysis.recommendation_reason }) : null,
        recommended ? el("a", { class: "btn btn--primary btn--sm", href: recommended.url, text: "عرض المنتج" }) : null,
      ]));
    }
    nodes.push(el("div", { class: "analysis" }, parts));
    return nodes;
  }

  /* =====================================================================
     Fitness & gear assistant: floating chat widget
     ===================================================================== */
  const panel = document.getElementById("ai-panel");
  const fab = document.querySelector("[data-ai-fab]");
  const root = document.getElementById("ai-assistant-root");
  const chat = { messages: storage.read(CHAT_KEY, []) || [], pending: false };
  let messagesBox; let chipsBox; let input; let sendButton;

  function setPanel(open) {
    panel.hidden = !open;
    fab.setAttribute("aria-expanded", String(open));
    if (open) setTimeout(() => input?.focus(), 60);
  }

  function saveChat() {
    chat.messages = chat.messages.slice(-30);
    storage.write(CHAT_KEY, chat.messages);
  }

  function recCard(rec) {
    return el("article", { class: "rec-card" }, [
      rec.image
        ? el("img", { class: "rec-card__img", src: rec.image, alt: "", loading: "lazy" })
        : el("span", { class: "rec-card__img img-placeholder", "aria-hidden": "true", text: "🏋️" }),
      el("div", { class: "rec-card__body" }, [
        el("a", { class: "rec-card__name", href: rec.url, text: rec.name }),
        el("p", { class: "rec-card__price", text: money(rec.price) }),
        rec.reason ? el("p", { class: "rec-card__reason", text: rec.reason }) : null,
        el("div", { class: "rec-card__actions" }, [
          el("a", { class: "btn btn--primary btn--sm", href: rec.url, text: "عرض المنتج" }),
          el("button", {
            type: "button", class: "btn-compare", "data-ai-compare": "", "data-product-id": String(rec.id),
            "data-product-name": rec.name, "data-product-image": rec.image || "", text: "✨ قارن",
          }),
        ]),
      ]),
    ]);
  }

  function renderMessages() {
    const nodes = [];
    if (!chat.messages.length) {
      nodes.push(el("div", { class: "bubble bubble--bot", text: "أهلاً بك! 👋 أنا مساعد اللياقة الذكي. احكيلي هدفك ومستواك وميزانيتك، وأرشحلك أنسب المنتجات المتوفرة عندنا مع نصائح للتمرين." }));
    }
    const lastIndex = chat.messages.length - 1;
    chat.messages.forEach((m, index) => {
      if (m.role === "user") { nodes.push(el("div", { class: "bubble bubble--user", text: m.text })); return; }
      const content = [];
      if (m.note) content.push(el("p", { class: "bubble__note", text: m.note }));
      content.push(el("p", { text: m.text }));
      (m.recs || []).forEach((rec) => content.push(recCard(rec)));
      if (m.tips?.length) {
        content.push(el("div", { class: "tips" }, [el("strong", { text: "💡 نصائح" }), el("ul", {}, m.tips.map((t) => el("li", { text: t })))]));
      }
      if (index === lastIndex && m.suggestions?.length && !chat.pending) {
        content.push(el("div", { class: "chip-row" }, m.suggestions.map((s) =>
          el("button", { type: "button", class: "suggest-chip", text: s, onclick: () => sendMessage(s) }))));
      }
      nodes.push(el("div", { class: `bubble bubble--bot${m.error ? " bubble--error" : ""}` }, content));
    });
    if (chat.pending) {
      nodes.push(el("div", { class: "bubble bubble--bot bubble--typing", "aria-label": "المساعد يكتب" }, [el("span"), el("span"), el("span")]));
    }
    messagesBox.replaceChildren(...nodes);
    messagesBox.scrollTop = messagesBox.scrollHeight;

    chipsBox.hidden = chat.messages.length > 0;
    chipsBox.replaceChildren(...STARTERS.map((s) => el("button", { type: "button", class: "suggest-chip", text: s, onclick: () => sendMessage(s) })));
    syncCompareButtons();
  }

  async function sendMessage(text) {
    text = text.trim();
    if (!text || chat.pending) return;
    const history = chat.messages.filter((m) => !m.error).map((m) => ({ role: m.role, text: m.text })).slice(-16);
    chat.messages.push({ role: "user", text });
    chat.pending = true;
    input.value = "";
    input.disabled = sendButton.disabled = true;
    renderMessages();
    try {
      const data = await postJson(assistantUrl, { message: text, history });
      chat.messages.push({
        role: "assistant", text: data.reply, recs: data.recommendations || [], tips: data.tips || [],
        suggestions: data.suggestions || [], note: data.degraded ? data.note : "",
      });
    } catch (error) {
      chat.messages.push({ role: "assistant", text: error.message, error: true });
    } finally {
      chat.pending = false;
      input.disabled = sendButton.disabled = false;
      saveChat();
      renderMessages();
      input.focus();
    }
  }

  function initChat() {
    if (!panel || !fab || !root) return;
    root.replaceChildren(
      el("div", { class: "chat" }, [
        (messagesBox = el("div", { class: "chat__messages", role: "log", "aria-live": "polite" })),
        (chipsBox = el("div", { class: "chat__chips chip-row" })),
        el("form", {
          class: "chat__form",
          onsubmit: (event) => { event.preventDefault(); sendMessage(input.value); },
        }, [
          (input = el("input", { type: "text", maxlength: "500", autocomplete: "off", placeholder: "اكتب سؤالك عن التمارين أو المعدات…", "aria-label": "رسالتك" })),
          (sendButton = el("button", { type: "submit", class: "chat__send", "aria-label": "إرسال", text: "➤" })),
        ]),
      ])
    );

    const closeButton = panel.querySelector("[data-ai-panel-close]");
    closeButton.before(el("button", {
      type: "button", class: "ai-panel__tool", text: "محادثة جديدة",
      onclick: () => { chat.messages = []; saveChat(); renderMessages(); input.focus(); },
    }));
    closeButton.addEventListener("click", () => setPanel(false));
    fab.addEventListener("click", () => setPanel(panel.hidden));
    renderMessages();
  }

  /* ---------------- wiring ---------------- */
  document.addEventListener("click", (event) => {
    const button = event.target.closest("[data-ai-compare]");
    if (!button) return;
    toggleCompare({
      id: Number(button.dataset.productId),
      name: button.dataset.productName || "منتج",
      image: button.dataset.productImage || "",
    });
  });

  renderBar();
  syncCompareButtons();
  initChat();
})();