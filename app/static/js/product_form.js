(() => {
  "use strict";

  const list = document.getElementById("variants-list");
  const template = document.getElementById("variant-row-template");
  const addButton = document.getElementById("add-variant-btn");
  const dataNode = document.getElementById("variants-data");
  if (!list || !template || !addButton || !dataNode) return;

  const staticBase = list.dataset.staticBase || "/static/";
  const maxImageBytes = Number(list.dataset.maxImageBytes) || 4 * 1024 * 1024;
  let counter = 0;

  function refreshRows() {
    const rows = list.querySelectorAll(".variant-row");
    rows.forEach((row, index) => {
      row.querySelector(".variant-row__title").textContent = `المتغير رقم ${index + 1}`;
      row.querySelector("[data-remove-variant]").disabled = rows.length === 1;
    });
  }

  function showPreview(row, src) {
    const img = row.querySelector(".variant-row__preview");
    if (src) {
      img.src = src;
      img.hidden = false;
    } else {
      img.removeAttribute("src");
      img.hidden = true;
    }
  }

  function addRow(data = {}) {
    // Each row gets a unique numeric key; its fields are named v_<key>_<field>.
    // The server reads the keys from the repeated "variant_keys" inputs, so file
    // inputs always stay aligned with their row even when no file is chosen.
    const key = String(counter++);
    const row = template.content.firstElementChild.cloneNode(true);
    row.querySelector("[data-key-input]").value = key;
    row.querySelectorAll("[data-field]").forEach((input) => {
      input.name = `v_${key}_${input.dataset.field}`;
    });

    const field = (name) => row.querySelector(`[data-field="${name}"]`);
    field("id").value = data.id ?? "";
    field("color_name_ar").value = data.color_name_ar ?? "";
    field("color_hex").value = /^#[0-9a-f]{6}$/i.test(data.color_hex || "") ? data.color_hex : "#000000";
    field("size").value = data.size ?? "";
    field("stock_quantity").value = data.stock_quantity ?? 0;

    const hexLabel = row.querySelector(".color-hex");
    const syncHex = () => { hexLabel.textContent = field("color_hex").value.toUpperCase(); };
    field("color_hex").addEventListener("input", syncHex);
    syncHex();

    const existingSrc = data.image_url ? staticBase + data.image_url : null;
    showPreview(row, existingSrc);

    field("image").addEventListener("change", (event) => {
      const file = event.target.files[0];
      if (!file) { showPreview(row, existingSrc); return; }
      if (file.size > maxImageBytes) {
        alert(`حجم الصورة يجب ألا يتجاوز ${Math.round(maxImageBytes / 1048576)} ميجابايت.`);
        event.target.value = "";
        return;
      }
      showPreview(row, URL.createObjectURL(file));
    });

    row.querySelector("[data-remove-variant]").addEventListener("click", () => {
      row.remove();
      refreshRows();
    });

    list.appendChild(row);
    refreshRows();
    return row;
  }

  let initial = [];
  try { initial = JSON.parse(dataNode.textContent); } catch (_) { /* start empty */ }
  (initial.length ? initial : [{}]).forEach((data) => addRow(data));

  addButton.addEventListener("click", () => {
    addRow().querySelector('[data-field="color_name_ar"]').focus();
  });
})();