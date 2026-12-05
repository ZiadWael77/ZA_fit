(() => {
  "use strict";

  /* ---------------- toast ---------------- */
  const toastEl = document.getElementById("toast");
  let toastTimer;
  function showToast(message) {
    if (!toastEl) return;
    toastEl.textContent = message;
    toastEl.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { toastEl.hidden = true; }, 3200);
  }
  window.showToast = showToast;

  /* ---------------- mobile nav ---------------- */
  const navToggle = document.getElementById("nav-toggle");
  const nav = document.getElementById("site-nav");
  navToggle?.addEventListener("click", () => {
    const open = nav.classList.toggle("is-open");
    navToggle.setAttribute("aria-expanded", String(open));
  });


  /* ---------------- product page: variant selector ---------------- */
  function initProductPage() {
    const dataNode = document.getElementById("product-data");
    if (!dataNode) return;

    const product = JSON.parse(dataNode.textContent);
    const staticBase = document.body.dataset.staticBase || "/static/";
    const maxQty = Number(document.body.dataset.maxQty) || 10;

    const $ = (id) => document.getElementById(id);
    const mainImage = $("main-image");
    const placeholder = $("main-placeholder");
    const colorBox = $("color-options");
    const sizeBox = $("size-options");
    const colorLabel = $("color-label");
    const stockText = $("stock-text");
    const qtyInput = $("qty-input");
    const message = $("form-message");

    // Group variants by color
    const colors = [];
    const byKey = new Map();
    product.variants.forEach((variant) => {
      const key = `${variant.color_name}|${variant.color_hex}`;
      if (!byKey.has(key)) {
        const color = { key, name: variant.color_name, hex: variant.color_hex, variants: [], image: null };
        byKey.set(key, color);
        colors.push(color);
      }
      const color = byKey.get(key);
      color.variants.push(variant);
      if (!color.image && variant.image_url) color.image = variant.image_url;
    });
    const hasStock = (color) => color.variants.some((v) => v.stock > 0);

    const state = { color: null, variant: null };

    function setMessage(text, kind = "error") {
      message.textContent = text;
      message.className = `form-message form-message--${kind}`;
      message.hidden = !text;
    }

    function showImage(color) {
      if (color.image) {
        mainImage.src = staticBase + color.image;
        mainImage.hidden = false;
        placeholder.hidden = true;
      } else {
        mainImage.hidden = true;
        placeholder.hidden = false;
      }
    }

    function renderColors() {
      colorBox.replaceChildren(
        ...colors.map((color) => {
          const button = document.createElement("button");
          button.type = "button";
          button.className = "swatch-btn" + (hasStock(color) ? "" : " is-soldout");
          button.style.setProperty("--swatch", color.hex);
          button.title = hasStock(color) ? color.name : `${color.name} (غير متوفر)`;
          button.setAttribute("aria-label", button.title);
          button.setAttribute("aria-pressed", String(state.color === color));
          button.addEventListener("click", () => selectColor(color));
          return button;
        })
      );
    }

    function renderSizes() {
      sizeBox.replaceChildren(
        ...state.color.variants.map((variant) => {
          const button = document.createElement("button");
          button.type = "button";
          button.className = "size-btn";
          button.textContent = variant.size;
          const out = variant.stock <= 0;
          button.disabled = out; // out-of-stock sizes cannot be chosen
          if (out) button.title = "غير متوفر";
          button.setAttribute("aria-pressed", String(state.variant === variant));
          button.addEventListener("click", () => selectVariant(variant));
          return button;
        })
      );
    }

    function updateStockText() {
      const v = state.variant;
      if (!v) {
        stockText.textContent = hasStock(state.color) ? "اختر المقاس لعرض التوفر." : "هذا اللون غير متوفر حالياً.";
        stockText.className = "stock-text" + (hasStock(state.color) ? "" : " is-out");
      } else if (v.stock <= 5) {
        stockText.textContent = `تبقى ${v.stock} قطع فقط!`;
        stockText.className = "stock-text is-low";
      } else {
        stockText.textContent = "متوفر في المخزون";
        stockText.className = "stock-text is-ok";
      }
    }

    function clampQty() {
      const limit = state.variant ? Math.max(1, Math.min(state.variant.stock, maxQty)) : 1;
      qtyInput.max = String(limit);
      const value = Math.min(Math.max(parseInt(qtyInput.value, 10) || 1, 1), limit);
      qtyInput.value = String(value);
      return value;
    }

    function selectColor(color) {
      state.color = color;
      state.variant = null;
      colorLabel.textContent = color.name;
      showImage(color);
      renderColors();
      const available = color.variants.filter((v) => v.stock > 0);
      if (available.length === 1) state.variant = available[0]; // only one choice: preselect it
      renderSizes();
      updateStockText();
      qtyInput.value = "1";
      clampQty();
      setMessage("");
    }

    function selectVariant(variant) {
      state.variant = variant;
      renderSizes();
      updateStockText();
      qtyInput.value = "1";
      clampQty();
      setMessage("");
    }

    $("qty-minus").addEventListener("click", () => { qtyInput.value = String(clampQty() - 1); clampQty(); });
    $("qty-plus").addEventListener("click", () => { qtyInput.value = String(clampQty() + 1); clampQty(); });
    qtyInput.addEventListener("change", clampQty);

    $("add-to-cart").addEventListener("click", () => {
      const v = state.variant;
      if (!v) return setMessage(state.color && !hasStock(state.color) ? "هذا اللون غير متوفر حالياً." : "يرجى اختيار المقاس أولاً.");
      if (v.stock <= 0) return setMessage("هذا المقاس غير متوفر حالياً.");

      const result = window.Cart.add(v.id, clampQty(), v.stock);
      if (!result.ok) return setMessage(result.message);
      setMessage("");
      showToast("تمت إضافة المنتج إلى السلة ✓");
    });

    selectColor(colors.find(hasStock) || colors[0]);
  }

  initProductPage();
})();