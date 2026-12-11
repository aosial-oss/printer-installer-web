const selectEl = document.getElementById("printer-select");
const previewEl = document.getElementById("preview");
const errorBox = document.getElementById("error-box");
const btnAdd = document.getElementById("btn-add");

let printers = [];

function showError(msg) {
  errorBox.textContent = msg;
  errorBox.hidden = false;
  btnAdd.disabled = true;
}

function clearError() {
  errorBox.textContent = "";
  errorBox.hidden = true;
}

function escapeHtml(str) {
  return String(str)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function getSelectedPrinter() {
  const idx = Number(selectEl.value);
  return Number.isInteger(idx) ? printers[idx] || null : null;
}

function updatePreview() {
  const p = getSelectedPrinter();
  if (!p) {
    previewEl.textContent = "";
    btnAdd.disabled = true;
    return;
  }

  const locPart = p.lokalizacja ? ` | Lokalizacja: <strong>${escapeHtml(p.lokalizacja)}</strong>` : "";
  const puText = p.publicUser ? "TAK" : "NIE";

  previewEl.innerHTML =
    `Nazwa: <strong>${escapeHtml(p.nazwa)}</strong> | IP: <strong>${escapeHtml(p.ip)}</strong>${locPart}<br>` +
    `Sterownik: ${escapeHtml(p.sterownik)} | Public User: ${puText}`;
  btnAdd.disabled = false;
}

function dodajDrukarke({ nazwa, ip, sterownik, publicUser }) {
  const puFlag = publicUser ? "1" : "0";
  const payload = `${nazwa}|${ip}|${sterownik}|${puFlag}`;
  window.location.href = `drukarka://${encodeURIComponent(payload)}`;
}

async function initPrinters() {
  clearError();

  try {
    const res = await fetch("/api/printers");
    if (!res.ok) {
      throw new Error(`Błąd serwera (${res.status})`);
    }
    const rawData = await res.json();

    printers = Array.isArray(rawData)
      ? rawData.filter((p) => p && p.nazwa && p.ip && p.sterownik)
      : [];

    if (printers.length === 0) {
      selectEl.innerHTML = `<option value="">Brak dostępnych drukarek</option>`;
      previewEl.textContent = "";
      showError("Lista drukarek w printers.csv jest pusta lub nie zawiera wymaganych pól (nazwa, ip, sterownik).");
      return;
    }

    selectEl.innerHTML = "";
    printers.forEach((p, idx) => {
      const opt = document.createElement("option");
      opt.value = String(idx);
      opt.textContent = p.lokalizacja
        ? `${p.nazwa} (${p.ip} — ${p.lokalizacja})`
        : `${p.nazwa} (${p.ip})`;
      selectEl.appendChild(opt);
    });

    selectEl.disabled = false;
    updatePreview();
  } catch (err) {
    selectEl.innerHTML = `<option value="">Błąd wczytywania listy</option>`;
    previewEl.textContent = "";
    showError(`Nie udało się pobrać listy drukarek: ${err.message}`);
  }
}

selectEl.addEventListener("change", updatePreview);
btnAdd.addEventListener("click", () => {
  const p = getSelectedPrinter();
  if (p) dodajDrukarke(p);
});

initPrinters();