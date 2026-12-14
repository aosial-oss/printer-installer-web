const searchInput = document.getElementById("search-input");
const filtersContainer = document.getElementById("location-filters");
const listContainer = document.getElementById("printers-list");
const resultsCountEl = document.getElementById("results-count");
const errorBox = document.getElementById("error-box");

let allPrinters = [];
let activeLocation = "ALL";
let searchQuery = "";

function showError(msg) {
  errorBox.textContent = msg;
  errorBox.hidden = false;
}

function clearError() {
  errorBox.textContent = "";
  errorBox.hidden = true;
}

function escapeHtml(str) {
  return String(str ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function dodajDrukarke({ nazwa, ip, sterownik, publicUser }) {
  const puFlag = publicUser ? "1" : "0";
  const payload = `${nazwa}|${ip}|${sterownik}|${puFlag}`;
  window.location.href = `drukarka://${encodeURIComponent(payload)}`;
}

function renderLocationFilters() {
  const locations = [...new Set(
    allPrinters.map((p) => p.lokalizacja).filter(Boolean)
  )].sort();

  const buttons = [
    `<button type="button" class="filter-btn ${activeLocation === "ALL" ? "active" : ""}" data-loc="ALL">Wszystkie</button>`,
    ...locations.map(
      (loc) =>
        `<button type="button" class="filter-btn ${activeLocation === loc ? "active" : ""}" data-loc="${escapeHtml(loc)}">${escapeHtml(loc)}</button>`
    ),
  ];

  filtersContainer.innerHTML = buttons.join("");
}

function getFilteredPrinters() {
  const q = searchQuery.trim().toLowerCase();

  return allPrinters.filter((p) => {
    if (activeLocation !== "ALL" && p.lokalizacja !== activeLocation) {
      return false;
    }
    if (!q) return true;

    const haystack = [
      p.nazwa,
      p.ip,
      p.sterownik,
      p.lokalizacja,
      p.mapName,
      p.opis,
    ]
      .filter(Boolean)
      .join(" ")
      .toLowerCase();

    return haystack.includes(q);
  });
}

function renderPrinters() {
  const filtered = getFilteredPrinters();
  resultsCountEl.textContent = `Wyświetlono: ${filtered.length} z ${allPrinters.length}`;

  if (filtered.length === 0) {
    listContainer.innerHTML = `<p class="empty-state">Brak drukarek spełniających kryteria wyszukiwania.</p>`;
    return;
  }

  listContainer.innerHTML = filtered
    .map((p) => {
      const idx = allPrinters.indexOf(p);
      const isBlocked = p.dostepna === false;
      const hasCoords = p.posX !== null && p.posY !== null && p.mapName;

      const locBadge = p.lokalizacja
        ? `<span class="badge">${escapeHtml(p.lokalizacja)}</span>`
        : "";
      const blockedBadge = isBlocked
        ? `<span class="badge badge-blocked">Kontakt z IT</span>`
        : "";

      const detailsHtml = `
        <div class="card-details">
          ${p.opis ? `<div class="printer-desc">${escapeHtml(p.opis)}</div>` : ""}
          ${p.ip ? `<div><strong>IP:</strong> ${escapeHtml(p.ip)}</div>` : ""}
          ${p.mapName ? `<div><strong>Mapa:</strong> ${escapeHtml(p.mapName)}</div>` : ""}
          ${p.sterownik ? `<div><strong>Sterownik:</strong> ${escapeHtml(p.sterownik)}</div>` : ""}
          ${!isBlocked ? `<div><strong>Public User:</strong> ${p.publicUser ? "TAK" : "NIE"}</div>` : ""}
        </div>
      `;

      const blockText = p.powodBlokady || "Skontaktuj się z działem IT w celu dodania tej drukarki.";
      const blockedNotice = isBlocked
        ? `<div class="blocked-box">${escapeHtml(blockText)}</div>`
        : "";

      const mapButton = hasCoords
        ? `<button type="button" class="btn-outline" disabled title="Widok mapy w Etapie 3">Pokaż na mapie</button>`
        : "";

      return `
        <article class="printer-card ${isBlocked ? "blocked" : ""}">
          <div>
            <div class="card-header">
              <h3 class="printer-name">${escapeHtml(p.nazwa)}</h3>
              <div class="badges">${locBadge}${blockedBadge}</div>
            </div>
            ${detailsHtml}
          </div>
          ${blockedNotice}
          <div class="card-actions">
            <button
              type="button"
              class="btn-install"
              data-idx="${idx}"
              ${isBlocked ? "disabled" : ""}
            >
              ${isBlocked ? "Zablokowana" : "Dodaj drukarkę"}
            </button>
            ${mapButton}
          </div>
        </article>
      `;
    })
    .join("");
}

async function initPrinters() {
  clearError();

  try {
    const res = await fetch("/api/printers");
    if (!res.ok) throw new Error(`Błąd serwera (${res.status})`);
    const rawData = await res.json();

    allPrinters = Array.isArray(rawData)
      ? rawData.filter((p) => p && p.nazwa)
      : [];

    if (allPrinters.length === 0) {
      resultsCountEl.textContent = "0 drukarek";
      listContainer.innerHTML = `<p class="empty-state">Lista drukarek w pliku CSV jest pusta.</p>`;
      return;
    }

    renderLocationFilters();
    renderPrinters();
  } catch (err) {
    resultsCountEl.textContent = "Błąd";
    listContainer.innerHTML = "";
    showError(`Nie udało się pobrać listy drukarek: ${err.message}`);
  }
}

searchInput.addEventListener("input", (e) => {
  searchQuery = e.target.value;
  renderPrinters();
});

filtersContainer.addEventListener("click", (e) => {
  const btn = e.target.closest(".filter-btn");
  if (!btn) return;
  activeLocation = btn.dataset.loc;
  renderLocationFilters();
  renderPrinters();
});

listContainer.addEventListener("click", (e) => {
  const btn = e.target.closest(".btn-install");
  if (!btn || btn.disabled) return;
  const p = allPrinters[Number(btn.dataset.idx)];
  if (p && p.dostepna !== false) {
    dodajDrukarke(p);
  }
});

initPrinters();