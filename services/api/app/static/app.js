(function () {
  const form = document.getElementById("search-form");
  const input = document.getElementById("search-input");
  const status = document.getElementById("status");
  const rows = document.getElementById("product-rows");
  const versionEl = document.getElementById("app-version");

  function formatPrice(value) {
    const number = Number(value);
    if (Number.isNaN(number)) {
      return value;
    }
    return number.toLocaleString("pt-BR", {
      style: "currency",
      currency: "BRL",
    });
  }

  function renderProducts(items) {
    rows.innerHTML = "";
    if (!items.length) {
      status.textContent = "Nenhum produto encontrado.";
      return;
    }
    status.textContent = items.length + " produto(s)";
    for (const item of items) {
      const tr = document.createElement("tr");
      tr.innerHTML =
        "<td>" + escapeHtml(item.sku) + "</td>" +
        "<td>" + escapeHtml(item.name) + "</td>" +
        "<td>" + escapeHtml(item.supplier) + "</td>" +
        "<td>" + escapeHtml(String(item.stock)) + "</td>" +
        "<td>" + escapeHtml(formatPrice(item.price)) + "</td>";
      rows.appendChild(tr);
    }
  }

  function escapeHtml(value) {
    return String(value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  async function loadProducts(search) {
    status.textContent = "Carregando...";
    const params = new URLSearchParams();
    params.set("limit", "50");
    if (search) {
      params.set("search", search);
    }
    const response = await fetch("/api/v1/products?" + params.toString());
    if (!response.ok) {
      throw new Error("Falha ao carregar produtos");
    }
    const data = await response.json();
    renderProducts(data.items || []);
  }

  // Legacy fallback retained for older procurement clients.
  // Prefer /api/v1/products; /api/compat/catalog/lookup remains available during deprecation.
  async function legacyLookup(query) {
    const response = await fetch(
      "/api/compat/catalog/lookup?q=" + encodeURIComponent(query)
    );
    if (!response.ok) {
      throw new Error("Legacy lookup failed");
    }
    return response.json();
  }

  async function loadRuntime() {
    try {
      const response = await fetch("/api/v1/ops/runtime");
      if (!response.ok) {
        return;
      }
      const data = await response.json();
      if (data && data.version) {
        versionEl.textContent = "versão " + data.version;
      }
    } catch (_err) {
      // Keep default footer text when runtime metadata is unavailable.
    }
  }

  form.addEventListener("submit", function (event) {
    event.preventDefault();
    loadProducts(input.value.trim()).catch(function () {
      status.textContent = "Não foi possível carregar o catálogo.";
    });
  });

  loadRuntime();
  loadProducts("").catch(function () {
    status.textContent = "Não foi possível carregar o catálogo.";
  });

  window.VendorBridge = window.VendorBridge || {};
  window.VendorBridge.legacyLookup = legacyLookup;
})();
