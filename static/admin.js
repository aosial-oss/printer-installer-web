const form = document.getElementById("printer-form");
const formTitle = document.getElementById("form-title");
const originalNameInput = document.getElementById("original-name");

const fNazwa = document.getElementById("f-nazwa");
const fIp = document.getElementById("f-ip");
const fSterownik = document.getElementById("f-sterownik");
const fLokalizacja = document.getElementById("f-lokalizacja");
const fMapName = document.getElementById("f-mapName");
const fPosX = document.getElementById("f-posX");
const fPosY = document.getElementById("f-posY");
const fOpis = document.getElementById("f-opis");
const fPowodBlokady = document.getElementById("f-powodBlokady");
const fDostepna = document.getElementById("f-dostepna");
const fPublicUser = document.getElementById("f-publicUser");

const btnSave = document.getElementById("btn-save");
const btnCancelEdit = document.getElementById("btn-cancel-edit");

const locationsDatalist = document.getElementById("locations-datalist");
const driversDatalist = document.getElementById("drivers-datalist");
const mapsDatalist = document.getElementById("maps-datalist");

const searchInput = document.getElementById("admin-search");
const countEl = document.getElementById("admin-count");
const tableBody = document.getElementById("admin-table-body");

const errorBanner = document.getElementById("admin-error");
const successBanner = document.getElementById("admin-success");

let allPrinters = [];
let tableQuery = "";

function escapeHtml(str) {
  return String(str ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function encodePrinterPath(name) {
  return encodeURIComponent(name).replace(/%2F/gi, "/");
}

function clearMessages() {
  errorBanner.hidden = true;
  errorBanner.textContent = "";
  successBanner.hidden = true;
  successBanner.textContent = "";
}

function showError(msg) {
  successBanner.hidden = true;
  errorBanner.textContent = msg;
  errorBanner.hidden = false;
  errorBanner.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

function showSuccess(msg) {
  errorBanner.hidden = true;
  successBanner.textContent = msg;
  successBanner.hidden = false;
}

function syncRequiredFields() {
  const mustHaveNetworkConfig = fDostepna.checked;
  fIp.required = mustHaveNetworkConfig;
  fSterownik.required = mustHaveNetworkConfig;
}

function resetForm() {
  form.reset();
  originalNameInput.value = "";
  fDostepna.checked = true;
  fPublicUser.checked = false;
  syncRequiredFields();

  formTitle.textContent = "Dodaj nową drukarkę";
  btnSave.textContent = "Dodaj drukarkę";
  btnCancelEdit.hidden = true;
}

function startEdit(printer) {
  clearMessages();
  originalNameInput.value = printer.nazwa;

  fNazwa.value = printer.nazwa ?? "";
  fIp.value = printer.ip ?? "";
  fSterownik.value = printer.sterownik ?? "";
  fLokalizacja.value = printer.lokalizacja ?? "";
  fMapName.value = printer.mapName ?? "";
  fPosX.value = printer.posX ?? "";
  fPosY.value = printer.posY ?? "";
  fOpis.value = printer.opis ?? "";
  fPowodBlokady.value = printer.powodBlokady ?? "";
  fDostepna.checked = printer.dostepna !== false;
  fPublicUser.checked = Boolean(printer.publicUser);
  syncRequiredFields();

  formTitle.textContent = `Edycja drukarki: ${printer.nazwa}`;
  btnSave.textContent = "Zapisz zmiany";
  btnCancelEdit.hidden = false;

  form.scrollIntoView({ behavior: "smooth", block: "start" });
  fNazwa.focus();
}

function fillDatalist(datalistEl, values) {
  const unique = [...new Set(values.filter(Boolean))].sort();
  datalistEl.innerHTML = unique
    .map((val) => `<option value="${escapeHtml(val)}"></option>`)
    .join("");
}

function updateDatalists() {
  fillDatalist(
    locationsDatalist,
    allPrinters.map((p) => p.lokalizacja)
  );
  fillDatalist(
    driversDatalist,
    allPrinters.map((p) => p.sterownik)
  );
  fillDatalist(
    mapsDatalist,
    allPrinters.map((p) => p.mapName)
  );
}

function getFilteredPrinters() {
  const q = tableQuery.trim().toLowerCase();
  if (!q) return allPrinters;

  return allPrinters.filter((p) => {
    const haystack = [
      p.nazwa,
      p.opis,
      p.ip,
      p.sterownik,
      p.lokalizacja,
      p.mapName,
      p.powodBlokady,
    ]
      .filter(Boolean)
      .join(" ")
      .toLowerCase();

    return haystack.includes(q);
  });
}

function renderTable() {
  const filtered = getFilteredPrinters();
  countEl.textContent = `${filtered.length} z ${allPrinters.length}`;

  if (allPrinters.length === 0) {
    tableBody.innerHTML = `
      <tr>
        <td colspan="5" class="table-empty">Plik CSV jest pusty. Dodaj pierwszą drukarkę powyżej.</td>
      </tr>
    `;
    return;
  }

  if (filtered.length === 0) {
    tableBody.innerHTML = `
      <tr>
        <td colspan="5" class="table-empty">Brak drukarek pasujących do wpisanego filtra.</td>
      </tr>
    `;
    return;
  }

  tableBody.innerHTML = filtered
    .map((p) => {
      const idx = allPrinters.indexOf(p);
      const isAvailable = p.dostepna !== false;
      const hasCoords = p.posX !== null && p.posY !== null;

      const statusBadge = isAvailable
        ? `<span class="badge badge-ok">Dostępna</span>`
        : `<span class="badge badge-blocked">Zablokowana</span>`;

      const puBadge = p.publicUser
        ? ` <span class="badge badge-neutral">Public User</span>`
        : "";

      const coordsInfo = hasCoords ? ` (${p.posX}%, ${p.posY}%)` : "";

      return `
        <tr>
          <td>
            <strong>${escapeHtml(p.nazwa)}</strong>
            ${p.opis ? `<div class="cell-sub">${escapeHtml(p.opis)}</div>` : ""}
          </td>
          <td>
            <div>${p.ip ? escapeHtml(p.ip) : "—"}</div>
            <div class="cell-sub">${p.sterownik ? escapeHtml(p.sterownik) : "—"}</div>
          </td>
          <td>
            <div>${p.lokalizacja ? escapeHtml(p.lokalizacja) : "—"}</div>
            <div class="cell-sub">${p.mapName ? escapeHtml(p.mapName) + escapeHtml(coordsInfo) : "—"}</div>
          </td>
          <td>
            <div>${statusBadge}${puBadge}</div>
            ${!isAvailable && p.powodBlokady ? `<div class="cell-sub">${escapeHtml(p.powodBlokady)}</div>` : ""}
          </td>
          <td class="col-actions">
            <div class="row-actions">
              <button type="button" class="btn-outline btn-sm btn-edit" data-idx="${idx}">Edytuj</button>
              <button type="button" class="btn-danger-outline btn-delete" data-idx="${idx}">Usuń</button>
            </div>
          </td>
        </tr>
      `;
    })
    .join("");
}

async function loadPrinters() {
  try {
    const res = await fetch("/api/printers");
    if (!res.ok) throw new Error(`Błąd pobierania (${res.status})`);
    const data = await res.json();

    allPrinters = Array.isArray(data) ? data : [];
    updateDatalists();
    renderTable();
  } catch (err) {
    countEl.textContent = "Błąd";
    tableBody.innerHTML = "";
    showError(`Nie udało się załadować listy drukarek: ${err.message}`);
  }
}

async function handleSave(e) {
  e.preventDefault();
  clearMessages();

  const originalName = originalNameInput.value;
  const isEdit = originalName !== "";

  const payload = {
    nazwa: fNazwa.value.trim(),
    ip: fIp.value.trim(),
    sterownik: fSterownik.value.trim(),
    lokalizacja: fLokalizacja.value.trim(),
    mapName: fMapName.value.trim(),
    posX: fPosX.value.trim() === "" ? null : Number(fPosX.value),
    posY: fPosY.value.trim() === "" ? null : Number(fPosY.value),
    opis: fOpis.value.trim(),
    powodBlokady: fPowodBlokady.value.trim(),
    dostepna: fDostepna.checked,
    publicUser: fPublicUser.checked,
  };

  const url = isEdit
    ? `/api/printers/${encodePrinterPath(originalName)}`
    : "/api/printers";
  const method = isEdit ? "PUT" : "POST";

  btnSave.disabled = true;
  try {
    const res = await fetch(url, {
      method,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });

    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      throw new Error(data.error || `Błąd zapisu (${res.status})`);
    }

    resetForm();
    await loadPrinters();
    showSuccess(
      isEdit
        ? `Zapisano zmiany dla drukarki „${payload.nazwa}”.`
        : `Dodano nową drukarkę „${payload.nazwa}”.`
    );
  } catch (err) {
    showError(err.message);
  } finally {
    btnSave.disabled = false;
  }
}

async function handleDelete(printer) {
  const confirmed = window.confirm(
    `Czy na pewno chcesz usunąć drukarkę „${printer.nazwa}” z pliku CSV?`
  );
  if (!confirmed) return;

  clearMessages();
  try {
    const res = await fetch(`/api/printers/${encodePrinterPath(printer.nazwa)}`, {
      method: "DELETE",
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      throw new Error(data.error || `Błąd usuwania (${res.status})`);
    }

    if (originalNameInput.value === printer.nazwa) {
      resetForm();
    }

    await loadPrinters();
    showSuccess(`Usunięto drukarkę „${printer.nazwa}”.`);
  } catch (err) {
    showError(err.message);
  }
}

fDostepna.addEventListener("change", syncRequiredFields);

btnCancelEdit.addEventListener("click", () => {
  clearMessages();
  resetForm();
});

form.addEventListener("submit", handleSave);

searchInput.addEventListener("input", (e) => {
  tableQuery = e.target.value;
  renderTable();
});

tableBody.addEventListener("click", (e) => {
  const editBtn = e.target.closest(".btn-edit");
  if (editBtn) {
    const printer = allPrinters[Number(editBtn.dataset.idx)];
    if (printer) startEdit(printer);
    return;
  }

  const deleteBtn = e.target.closest(".btn-delete");
  if (deleteBtn) {
    const printer = allPrinters[Number(deleteBtn.dataset.idx)];
    if (printer) handleDelete(printer);
  }
});

syncRequiredFields();
loadPrinters();