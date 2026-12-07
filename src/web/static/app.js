// interfejs launchera: pobiera stan z Pythona (/api/...), rysuje go i wysyla akcje uzytkownika
// sam nic nie sprawdza, bledy danych przychodza z logiki (LauncherError) i sa tylko pokazywane

"use strict";

const TOKEN = document.querySelector('meta[name="launcher-token"]').content;

const LOADER_NAMES = { fabric: "Fabric", forge: "Forge", neoforge: "NeoForge", quilt: "Quilt" };

// kolory pikseli ikony dla kazdego loadera, od ciemnego do jasnego
const LOADER_SHADES = {
  fabric: ["#6f6346", "#9c8c64", "#c4b388", "#e6d9b4"],
  forge: ["#30455f", "#4c6a8f", "#7d9cc4", "#b3c8e2"],
  neoforge: ["#7a3a17", "#b65a26", "#e98a45", "#f6bb82"],
  quilt: ["#4c3473", "#7854ab", "#b48ae6", "#dcc5f7"],
};

const app = {
  state: null,
  selected: null,
  catalog: { items: [], source: null, notice: "" },
  drawerOpen: false,
  lastAdded: null,
  justCreated: null,
  pendingImport: null,
  pendingRestore: null,
  searchTimer: null,
  searchRun: 0,
};

const $ = (selector) => document.querySelector(selector);

// ---------- rozmowa z Pythonem ----------

async function call(method, params = {}) {
  try {
    const response = await fetch(`/api/${method}`, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Launcher-Token": TOKEN },
      body: JSON.stringify(params),
    });
    return await response.json();
  } catch {
    return { ok: false, error: "Aplikacja nie odpowiada. Uruchom ją ponownie.", kind: "Brak połączenia" };
  }
}

// akcja zmieniajaca dane: po sukcesie nowy stan + komunikat, po bledzie komunikat z nazwa bledu
async function act(method, params, { onError, button, busyLabel } = {}) {
  const restore = button ? busy(button, busyLabel) : null;
  const result = await call(method, params);
  if (restore) restore();
  if (!result.ok) {
    if (onError) onError(result);
    else toast(result.error, { kind: result.kind });
    return null;
  }
  if (result.state) setState(result.state, result.selected);
  if (result.message) toast(result.message);
  return result;
}

// przycisk w trakcie dluzszej akcji (pobieranie z internetu): wylaczony, z innym napisem
function busy(button, label = "Chwila…") {
  const previous = button.innerHTML;
  button.disabled = true;
  button.classList.add("is-busy");
  button.textContent = label;
  return () => {
    if (!button.isConnected) return;
    button.disabled = false;
    button.classList.remove("is-busy");
    button.innerHTML = previous;
  };
}

function setState(state, selected) {
  app.state = state;
  if (selected) app.selected = selected;
  if (!state.modpacks.some((pack) => pack.id === app.selected)) {
    app.selected = state.modpacks.length ? state.modpacks[0].id : null;
  }
  try { localStorage.setItem("selected", app.selected || ""); } catch { /* bez pamieci tez dziala */ }
  render();
}

const currentPack = () => app.state?.modpacks.find((pack) => pack.id === app.selected) || null;

// ---------- pomocnicze ----------

function esc(text) {
  return String(text).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
}

// polska odmiana: 1 mod, 2 mody, 5 modow
function plural(n, one, few, many) {
  if (n === 1) return one;
  const last = n % 10, lastTwo = n % 100;
  return last >= 2 && last <= 4 && (lastTwo < 12 || lastTwo > 14) ? few : many;
}

const modsLabel = (n) => `${n} ${plural(n, "mod", "mody", "modów")}`;
const loaderName = (loader) => LOADER_NAMES[loader] || loader;

function formatDate(iso, withTime = false) {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  const options = { day: "numeric", month: "long", year: "numeric" };
  if (withTime) Object.assign(options, { hour: "2-digit", minute: "2-digit" });
  return new Intl.DateTimeFormat("pl-PL", options).format(date);
}

// po "tys." i "mln" zawsze "pobrań"
const formatDownloads = (n) =>
  `${new Intl.NumberFormat("pl-PL", { notation: "compact", maximumFractionDigits: 1 }).format(n)} ${n >= 1000 ? "pobrań" : plural(n, "pobranie", "pobrania", "pobrań")}`;

const loaderStyle = (loader) => `--loader-color: var(--${esc(loader)}, var(--muted))`;

// ---------- ikona modpacka: pixel art 8x8 z nazwy, zawsze taki sam dla tej samej nazwy ----------

function hash(text) {
  let h = 2166136261;
  for (const ch of text) {
    h ^= ch.codePointAt(0);
    h = Math.imul(h, 16777619);
  }
  return h >>> 0;
}

function random(seed) {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function packIcon(name, loader, { building = false } = {}) {
  const shades = LOADER_SHADES[loader] || LOADER_SHADES.fabric;
  const next = random(hash(name.trim().toLowerCase() || "?"));
  let rects = "";
  for (let y = 0; y < 8; y++) {
    for (let x = 0; x < 4; x++) {
      const r = next();
      const shade = r < 0.34 ? 0 : r < 0.68 ? 1 : r < 0.9 ? 2 : 3;
      const delay = building ? ` style="animation-delay:${Math.round(next() * 240)}ms"` : "";
      // lewa polowa i jej odbicie, ikona wychodzi symetryczna jak herb
      rects += `<rect x="${x}" y="${y}" width="1" height="1" fill="${shades[shade]}"${delay}/>`;
      rects += `<rect x="${7 - x}" y="${y}" width="1" height="1" fill="${shades[shade]}"${delay}/>`;
    }
  }
  return `<span class="pack-icon${building ? " is-building" : ""}"><svg viewBox="0 0 8 8" shape-rendering="crispEdges" aria-hidden="true">${rects}</svg></span>`;
}

const slot = (name, size = "") =>
  `<span class="slot${size}" aria-hidden="true">${esc(name.trim().charAt(0).toUpperCase())}</span>`;

// ---------- rysowanie ----------

function render() {
  renderSidebar();
  renderMain();
  if (app.drawerOpen) renderDrawerHeader();
}

function renderSidebar() {
  const packs = app.state.modpacks;
  $("#pack-list").innerHTML = packs
    .map((pack) => `
      <button class="pack-item" data-action="select" data-id="${esc(pack.id)}"
              aria-current="${pack.id === app.selected}" style="${loaderStyle(pack.loader)}">
        ${packIcon(pack.name, pack.loader)}
        <span>
          <span class="pack-item-name">${esc(pack.name)}</span>
          <span class="pack-item-meta">${esc(loaderName(pack.loader))} ${esc(pack.game_version)}</span>
        </span>
        <span class="pack-item-count${pack.check.valid ? "" : " is-bad"}"
              title="${esc(pack.check.valid ? modsLabel(pack.mods.length) : "Modpack wymaga uwagi")}">${pack.mods.length}</span>
      </button>`)
    .join("");
  $("#db-info").innerHTML = `<strong>Baza danych SQLite</strong>${esc(app.state.database_path)}`;
}

function renderMain() {
  const main = $("#main");
  const pack = currentPack();
  if (!pack) {
    main.innerHTML = `
      <div class="empty">
        <div class="empty-art">
          ${packIcon("Survival", "fabric")}${packIcon("Technika", "neoforge")}${packIcon("Magia", "quilt")}
        </div>
        <h1 class="empty-title">Nie masz jeszcze modpacków</h1>
        <p class="empty-text">Modpack to zestaw modów dla jednej wersji gry i jednego loadera. Utwórz własny, zaimportuj z pliku albo wczytaj dwa przykładowe.</p>
        <div class="empty-actions">
          <button class="btn btn-primary" data-action="open-create">Utwórz modpack</button>
          <button class="btn btn-ghost" data-action="load-samples">Wczytaj przykładowe</button>
        </div>
      </div>`;
    return;
  }

  const total = pack.mods.length;
  main.innerHTML = `
    <header class="pack-head" style="${loaderStyle(pack.loader)}">
      ${packIcon(pack.name, pack.loader, { building: app.justCreated === pack.id })}
      <div>
        <h1 class="pack-title">${esc(pack.name)}</h1>
        <div class="pack-facts">
          <span class="chip chip-loader">${esc(loaderName(pack.loader))}</span>
          <span class="chip">Minecraft ${esc(pack.game_version)}</span>
          <span>Utworzony ${esc(formatDate(pack.created_at))}</span>
        </div>
      </div>
      <div class="pack-actions">
        <button class="btn btn-primary" data-action="open-drawer">Dodaj mod</button>
        <button class="btn btn-ghost btn-icon" data-action="toggle-menu" aria-haspopup="menu" aria-expanded="false" aria-label="Więcej akcji">
          <svg viewBox="0 0 16 16" aria-hidden="true"><rect x="2" y="7" width="2.4" height="2.4"/><rect x="6.8" y="7" width="2.4" height="2.4"/><rect x="11.6" y="7" width="2.4" height="2.4"/></svg>
        </button>
      </div>
    </header>

    ${readiness(pack)}

    <section class="mods" aria-labelledby="mods-title">
      <div class="section-head">
        <h2 class="section-title" id="mods-title">Mody</h2>
        ${total ? `<span class="section-note">Włączone: <b>${pack.active_count}</b> z <b>${total}</b>. Wyłączony mod zostaje w modpacku, ale nie trafi do gry.</span>` : ""}
      </div>
      ${total ? `<div class="mod-list">${pack.mods.map((mod) => modRow(mod)).join("")}</div>` : `
        <div class="mods-empty">
          <p>W tym modpacku nie ma jeszcze modów.</p>
          <button class="btn btn-primary btn-small" data-action="open-drawer">Dodaj pierwszy mod</button>
        </div>`}
    </section>

    ${backups(pack)}`;
  app.justCreated = null;
  app.lastAdded = null;
}

// panel "Gotowosc do gry": te same sprawdzenia, ktore beda przed uruchomieniem gry (UC14 krok 2)
function readiness(pack) {
  const check = pack.check;
  const items = [];

  if (check.conflicts.length) {
    const [a, b] = check.conflicts[0];
    items.push({ status: "bad", title: "Kompatybilność", text: `${a} koliduje z ${b}.` });
  } else {
    items.push({ status: "ok", title: "Kompatybilność", text: "Mody nie kolidują ze sobą." });
  }

  const absent = check.missing_dependencies.filter((m) => !m.disabled);
  const disabled = check.missing_dependencies.filter((m) => m.disabled);
  if (absent.length) {
    const names = [...new Set(absent.map((m) => m.dependency))];
    items.push({
      status: "bad", title: "Zależności",
      text: `Brakuje: ${names.join(", ")} (wymaga ${absent[0].mod}).`,
      action: `<button class="btn btn-ghost btn-small" data-action="install-deps">Pobierz brakujące</button>`,
    });
  } else if (disabled.length) {
    items.push({
      status: "warn", title: "Zależności",
      text: `Włącz ${disabled[0].dependency_name}, wymaga go ${disabled[0].mod}.`,
    });
  } else {
    items.push({ status: "ok", title: "Zależności", text: pack.mods.length ? "Wszystkie są w modpacku." : "Brak modów." });
  }

  if (check.files_missing) {
    items.push({
      status: "warn", title: "Pliki modów",
      text: `Do pobrania: ${check.files_missing} z ${check.files_total}.`,
      action: `<button class="btn btn-ghost btn-small" data-action="download-files">Pobierz pliki</button>`,
    });
  } else if (check.files_total) {
    const manual = check.without_file ? ` Bez pliku: ${check.without_file} (dodane ręcznie).` : "";
    items.push({ status: "ok", title: "Pliki modów", text: `Pobrane: ${check.files_total}.${manual}` });
  } else {
    items.push({
      status: "off", title: "Pliki modów",
      text: pack.mods.length ? "Mody dodane ręcznie nie mają plików. Pliki mają mody z Modrinth." : "Nic do pobrania.",
    });
  }

  items.push({ status: "off", title: "Uruchomienie gry", text: "Wymaga logowania kontem Microsoft. Będzie w następnej wersji." });

  return `
    <section class="ready" aria-labelledby="ready-title">
      <h2 class="visually-hidden" id="ready-title">Gotowość do gry</h2>
      ${items.map((item) => `
        <div class="ready-item is-${item.status}">
          <span class="lamp" aria-hidden="true"></span>
          <div class="ready-body">
            <div class="ready-title">${esc(item.title)}</div>
            <div class="ready-text">${esc(item.text)}</div>
          </div>
          ${item.action || ""}
        </div>`).join("")}
    </section>`;
}

function modRow(mod) {
  const notes = [];
  if (mod.missing_dependencies.length) notes.push(`<span class="bad">Brakuje: ${esc(mod.missing_dependencies.join(", "))}</span>`);
  else if (mod.dependencies.length) notes.push(`Wymaga: ${esc(mod.dependencies.join(", "))}`);
  if (mod.incompatible_with.length) notes.push(`<span class="warn">Koliduje z: ${esc(mod.incompatible_with.join(", "))}</span>`);
  if (mod.file_missing) notes.push(`<span class="warn">Plik niepobrany</span>`);
  const isNew = app.lastAdded === mod.id;
  return `
    <div class="mod-row${mod.enabled ? "" : " is-off"}${isNew ? " is-new" : ""}" style="${loaderStyle(mod.loader)}">
      ${slot(mod.name)}
      <div class="mod-info">
        <div class="mod-name">${esc(mod.name)}<span class="mod-version">${esc(mod.version)}</span></div>
        <div class="mod-meta">${esc(mod.id)}${notes.length ? ". " + notes.join(". ") : ""}</div>
      </div>
      <div class="mod-state">
        <span class="state-label">${mod.enabled ? "Włączony" : "Wyłączony"}</span>
        <button class="switch" role="switch" aria-checked="${mod.enabled}" aria-label="${esc(mod.name)} włączony"
                data-action="toggle" data-mod="${esc(mod.id)}"></button>
      </div>
      <button class="icon-btn remove-btn" data-action="remove" data-mod="${esc(mod.id)}" aria-label="Usuń ${esc(mod.name)} z modpacka">
        <svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3 4.5h10M6.5 4.5V3h3v1.5M4.5 4.5l.6 8.5h5.8l.6-8.5"/></svg>
      </button>
    </div>`;
}

// kopie zapasowe modpacka (UC11, UC12)
function backups(pack) {
  const list = pack.backups.length
    ? `<div class="backup-list">${pack.backups.map((backup) => `
        <div class="backup-row">
          <span class="backup-date">${esc(formatDate(backup.saved_at, true))}</span>
          <span class="backup-mods">${esc(modsLabel(backup.mods))}</span>
          <button class="btn btn-ghost btn-small" data-action="ask-restore" data-file="${esc(backup.file)}">Przywróć</button>
        </div>`).join("")}</div>`
    : `<p class="section-empty">Kopia zapisuje listę modów i to, które są włączone. Zrób ją przed większymi zmianami, żeby móc do nich wrócić.</p>`;
  return `
    <section class="backups" aria-labelledby="backups-title">
      <div class="section-head">
        <h2 class="section-title" id="backups-title">Kopie zapasowe</h2>
        <button class="btn btn-ghost btn-small" data-action="backup">Utwórz kopię</button>
      </div>
      ${list}
    </section>`;
}

// ---------- menu "Wiecej" ----------

function toggleMenu(button) {
  const menu = $("#pack-menu");
  if (!menu.hidden) return closeMenu();
  const rect = button.getBoundingClientRect();
  menu.hidden = false;
  menu.style.top = `${rect.bottom + 6}px`;
  menu.style.left = `${Math.max(12, rect.right - menu.offsetWidth)}px`;
  button.setAttribute("aria-expanded", "true");
  menu.querySelector(".menu-item").focus();
}

function closeMenu() {
  $("#pack-menu").hidden = true;
  document.querySelector('[data-action="toggle-menu"]')?.setAttribute("aria-expanded", "false");
}

// ---------- panel "Dodaj mod" ----------

async function openDrawer() {
  const pack = currentPack();
  if (!pack) return;
  app.drawerOpen = true;
  $("#drawer").hidden = false;
  $("#drawer-backdrop").hidden = false;
  renderDrawerHeader();
  resetCustomForm(pack);
  selectTab("catalog");
  $("#catalog-search").value = "";
  $("#catalog-search").focus();
  await loadCatalog();
}

function closeDrawer() {
  app.drawerOpen = false;
  $("#drawer").hidden = true;
  $("#drawer-backdrop").hidden = true;
}

function renderDrawerHeader() {
  const pack = currentPack();
  if (!pack) return closeDrawer();
  $("#drawer-sub").textContent = `do „${pack.name}”, ${loaderName(pack.loader)} ${pack.game_version}`;
}

// UC08: szukanie w Modrinth; kazde nowe zapytanie unieważnia poprzednie
async function loadCatalog() {
  const pack = currentPack();
  if (!pack) return;
  const run = ++app.searchRun;
  const query = $("#catalog-search").value.trim();
  $("#catalog").classList.add("is-loading");
  $("#catalog-caption").textContent = query ? `Szukam „${query}”…` : "Wczytuję katalog…";
  const result = await call("catalog", { modpack_id: pack.id, query });
  if (run !== app.searchRun) return;
  $("#catalog").classList.remove("is-loading");
  app.catalog = result.ok ? result : { items: [], source: "error", notice: result.error };
  renderCatalog();
}

function renderCatalog() {
  const pack = currentPack();
  const { items, source, notice } = app.catalog;
  const query = $("#catalog-search").value.trim().toLowerCase();
  const caption = $("#catalog-caption");

  if (source === "modrinth") {
    caption.textContent = query
      ? `Wyniki z Modrinth dla ${loaderName(pack.loader)} ${pack.game_version}`
      : `Najpopularniejsze w Modrinth dla ${loaderName(pack.loader)} ${pack.game_version}`;
    caption.className = "catalog-caption";
    $("#catalog").innerHTML = items.length
      ? items.map(catalogItem).join("")
      : `<p class="cat-empty">Nic nie znaleziono. Spróbuj innej nazwy.</p>`;
    return;
  }

  // bez internetu: katalog przykladowy, filtrowany lokalnie
  caption.textContent = `${notice} Pokazuję katalog przykładowy.`;
  caption.className = "catalog-caption is-offline";
  const visible = items.filter((item) => !query || item.name.toLowerCase().includes(query) || item.id.includes(query));
  const fits = visible.filter((item) => item.compatible).sort((a, b) => a.installed - b.installed);
  const others = visible.filter((item) => !item.compatible);
  const wasOpen = $(".cat-other")?.open;
  let html = fits.length
    ? fits.map(catalogItem).join("")
    : `<p class="cat-empty">W katalogu przykładowym nie ma modów dla tej wersji i loadera. Dodaj mod w zakładce „Własny mod”.</p>`;
  if (others.length) {
    html += `
      <details class="cat-other"${wasOpen ? " open" : ""}>
        <summary>Inne wersje i loadery (${others.length})</summary>
        <p class="cat-hint">Te mody są dla innej wersji gry albo innego loadera. Modpack ich nie przyjmie.</p>
        ${others.map(catalogItem).join("")}
      </details>`;
  }
  $("#catalog").innerHTML = html;
}

function catalogItem(item) {
  const action = item.installed && item.compatible
    ? `<span class="cat-installed">W modpacku</span>`
    : `<button class="btn btn-ghost btn-small" data-action="add-catalog" data-key="${esc(item.key)}" data-id="${esc(item.id)}">Dodaj</button>`;
  const icon = item.icon_url
    ? `<img class="cat-icon" src="${esc(item.icon_url)}" alt="" loading="lazy" referrerpolicy="no-referrer">`
    : slot(item.name, " slot-small");
  const meta = item.downloads !== undefined
    ? `<span class="cat-downloads">${esc(formatDownloads(item.downloads))}</span>`
    : `<span class="chip chip-small chip-loader">${esc(loaderName(item.loader))}</span>
       <span class="chip chip-small">${esc(item.game_version)}</span>`;
  return `
    <div class="cat-item" style="${loaderStyle(item.loader)}">
      ${icon}
      <div>
        <div class="cat-name">${esc(item.name)}${item.version ? `<span>${esc(item.version)}</span>` : ""}</div>
        <div class="cat-desc">${esc(item.description)}</div>
        <div class="cat-tags">${meta}</div>
      </div>
      ${action}
    </div>`;
}

function selectTab(name) {
  for (const tab of document.querySelectorAll(".tab")) {
    tab.setAttribute("aria-selected", String(tab.dataset.tab === name));
  }
  $("#panel-catalog").hidden = name !== "catalog";
  $("#panel-custom").hidden = name !== "custom";
}

function resetCustomForm(pack) {
  const form = $("#panel-custom");
  form.reset();
  $("#mod-loader").innerHTML = app.state.loaders
    .map((loader) => `<option value="${esc(loader)}">${esc(loaderName(loader))}</option>`).join("");
  $("#mod-loader").value = pack.loader;
  $("#mod-game-version").value = pack.game_version;
  showFormError("#custom-error", null);
}

function showFormError(selector, result) {
  const box = $(selector);
  if (!result) {
    box.hidden = true;
    box.innerHTML = "";
    return;
  }
  box.innerHTML = `<span>${esc(result.error)}</span><span class="kind">${esc(result.kind)}</span>`;
  box.hidden = false;
}

// ---------- okno "Nowy modpack" ----------

function openCreate() {
  const form = $("#create-form");
  form.reset();
  $("#game-versions").innerHTML = app.state.game_versions.map((v) => `<option value="${esc(v)}"></option>`).join("");
  $("#pack-version").value = app.state.game_versions.includes("1.20.1") ? "1.20.1" : app.state.game_versions[0];
  $("#loader-picker").innerHTML = app.state.loaders
    .map((loader, i) => `
      <label class="loader-option" style="${loaderStyle(loader)}">
        <input type="radio" name="loader" value="${esc(loader)}"${i === 0 ? " checked" : ""}>
        <span>${esc(loaderName(loader))}</span>
      </label>`).join("");
  showFormError("#create-error", null);
  updatePreview();
  $("#create-dialog").showModal();
  $("#pack-name").focus();
}

function updatePreview() {
  const name = $("#pack-name").value || "Nowy modpack";
  const loader = $("#create-form").elements.loader?.value || "fabric";
  $("#create-preview").innerHTML = packIcon(name, loader);
}

async function submitCreate(event) {
  event.preventDefault();
  const form = $("#create-form");
  const result = await act("create_modpack", {
    name: form.elements.name.value,
    game_version: form.elements.game_version.value,
    loader: form.elements.loader.value,
  }, { onError: (error) => showFormError("#create-error", error) });
  if (result) {
    app.justCreated = result.selected;
    $("#create-dialog").close();
    renderMain();
  }
}

// ---------- usuwanie modpacka ----------

function openDelete() {
  const pack = currentPack();
  if (!pack) return;
  $("#delete-title").textContent = `Usunąć „${pack.name}”?`;
  $("#delete-text").textContent = pack.mods.length
    ? `Modpack, ${modsLabel(pack.mods.length)} i pobrane pliki znikną. Kopie zapasowe zostaną. Tego nie da się cofnąć.`
    : "Modpack zniknie z bazy. Tego nie da się cofnąć.";
  $("#delete-dialog").showModal();
}

async function submitDelete(event) {
  event.preventDefault();
  const pack = currentPack();
  $("#delete-dialog").close();
  if (pack) await act("delete_modpack", { modpack_id: pack.id });
}

// ---------- import i eksport (UC09, UC10) ----------

async function startImport() {
  // w przegladarce nie ma systemowego okna, od razu wybor pliku (musi byc w tym samym kliknieciu)
  if (!app.state.native_dialogs) {
    $("#import-input").value = "";
    $("#import-input").click();
    return;
  }
  const choice = await call("choose_import_file");
  if (!choice.ok) return toast(choice.error, { kind: choice.kind });
  if (choice.path) await importFrom(choice.path);
}

async function uploadImport(file) {
  if (!file) return;
  const content = await file.text();
  const result = await call("upload_import", { file_name: file.name, content });
  if (!result.ok) return toast(result.error, { kind: result.kind });
  await importFrom(result.path);
}

async function importFrom(path, mode = "error") {
  const result = await act("import_modpack", { path, on_duplicate: mode }, {
    onError: (error) => {
      if (error.kind === "DuplicateError" && mode === "error") {
        app.pendingImport = path;
        $("#duplicate-text").textContent = `${error.error} Możesz zapisać go jako kopię albo nadpisać istniejący.`;
        $("#duplicate-dialog").showModal();
      } else {
        toast(error.error, { kind: error.kind });
      }
    },
  });
  if (result) app.justCreated = result.selected;
}

async function resolveDuplicate(mode) {
  $("#duplicate-dialog").close();
  if (app.pendingImport) await importFrom(app.pendingImport, mode);
  app.pendingImport = null;
}

async function exportPack(pack) {
  const result = await act("export_modpack", { modpack_id: pack.id });
  if (result?.path) {
    lastToastAction("Pokaż w Finderze", () => call("reveal", { path: result.path }));
  }
}

// ---------- kopie zapasowe (UC11, UC12) ----------

function askRestore(file) {
  const pack = currentPack();
  const backup = pack?.backups.find((b) => b.file === file);
  if (!backup) return;
  app.pendingRestore = file;
  $("#restore-title").textContent = `Przywrócić kopię z ${formatDate(backup.saved_at, true)}?`;
  $("#restore-text").textContent =
    `„${pack.name}” wróci do stanu z kopii: ${modsLabel(backup.mods)}. Obecna lista modów zostanie zastąpiona. Jeśli chcesz ją zachować, najpierw utwórz nową kopię.`;
  $("#restore-dialog").showModal();
}

async function submitRestore(event) {
  event.preventDefault();
  const pack = currentPack();
  const button = event.submitter || $("#restore-form .btn-primary");
  const restore = busy(button, "Przywracam…");
  await act("restore_backup", { modpack_id: pack.id, backup: app.pendingRestore });
  restore();
  $("#restore-dialog").close();
}

// ---------- usuwanie moda: pierwszy klik uzbraja przycisk, drugi usuwa ----------

function armRemove(button) {
  if (button.classList.contains("is-armed")) return true;
  for (const other of document.querySelectorAll(".remove-btn.is-armed")) disarm(other);
  button.classList.add("is-armed");
  button.dataset.label = button.innerHTML;
  button.textContent = "Usunąć?";
  button._timer = setTimeout(() => disarm(button), 3000);
  return false;
}

function disarm(button) {
  clearTimeout(button._timer);
  button.classList.remove("is-armed");
  if (button.dataset.label) button.innerHTML = button.dataset.label;
}

// ---------- komunikaty ----------

function toast(message, { kind } = {}) {
  const element = document.createElement("div");
  element.className = `toast${kind ? " is-error" : ""}`;
  element.setAttribute("role", kind ? "alert" : "status");
  element.innerHTML = `<span>${esc(message)}</span>${kind ? `<span class="kind">${esc(kind)}</span>` : ""}`;
  $("#toasts").append(element);
  element._timer = setTimeout(() => dismissToast(element), kind ? 6000 : 3200);
  return element;
}

function dismissToast(element) {
  element.classList.add("is-leaving");
  setTimeout(() => element.remove(), 220);
}

// dodaje przycisk do ostatniego komunikatu i przedluza jego czas
function lastToastAction(label, onClick) {
  const element = $("#toasts").lastElementChild;
  if (!element) return;
  clearTimeout(element._timer);
  const button = document.createElement("button");
  button.className = "toast-action";
  button.textContent = label;
  button.addEventListener("click", () => { onClick(); dismissToast(element); });
  element.append(button);
  element._timer = setTimeout(() => dismissToast(element), 8000);
}

// ---------- zdarzenia ----------

document.addEventListener("click", async (event) => {
  if (!event.target.closest("#pack-menu, [data-action='toggle-menu']")) closeMenu();
  const target = event.target.closest("[data-action]");
  if (!target) return;
  const pack = currentPack();
  const action = target.dataset.action;
  if (target.closest("#pack-menu")) closeMenu();
  switch (action) {
    case "select":
      app.selected = target.dataset.id;
      try { localStorage.setItem("selected", app.selected); } catch { /* nic */ }
      render();
      $("#main").scrollTop = 0;
      break;
    case "toggle-menu": toggleMenu(target); break;
    case "open-create": openCreate(); break;
    case "close-create": $("#create-dialog").close(); break;
    case "open-delete": openDelete(); break;
    case "close-delete": $("#delete-dialog").close(); break;
    case "open-drawer": openDrawer(); break;
    case "close-drawer": closeDrawer(); break;
    case "load-samples": await act("load_samples", {}); break;
    case "import": await startImport(); break;
    case "close-duplicate": $("#duplicate-dialog").close(); app.pendingImport = null; break;
    case "import-copy": await resolveDuplicate("copy"); break;
    case "import-overwrite": await resolveDuplicate("overwrite"); break;
    case "export": if (pack) await exportPack(pack); break;
    case "backup": if (pack) await act("create_backup", { modpack_id: pack.id }, { button: target, busyLabel: "Zapisuję…" }); break;
    case "ask-restore": askRestore(target.dataset.file); break;
    case "close-restore": $("#restore-dialog").close(); break;
    case "open-folder": if (pack) await call("open_folder", { modpack_id: pack.id }); break;
    case "install-deps":
      await act("install_dependencies", { modpack_id: pack.id }, { button: target, busyLabel: "Pobieram…" });
      break;
    case "download-files":
      await act("download_files", { modpack_id: pack.id }, { button: target, busyLabel: "Pobieram…" });
      break;
    case "toggle":
      await act("toggle_mod", { modpack_id: pack.id, mod_id: target.dataset.mod });
      break;
    case "remove":
      if (armRemove(target)) await act("remove_mod", { modpack_id: pack.id, mod_id: target.dataset.mod });
      break;
    case "add-catalog": {
      const result = await act("add_catalog_mod", { modpack_id: pack.id, key: target.dataset.key },
        { button: target, busyLabel: "Dodaję…" });
      if (result) {
        app.lastAdded = target.dataset.id;
        renderMain();
        markInstalled(target.dataset.id);
      }
      break;
    }
  }
});

// po dodaniu moda oznaczamy go w katalogu bez ponownego szukania
function markInstalled(modId) {
  const ids = new Set(currentPack()?.mods.map((mod) => mod.id));
  for (const item of app.catalog.items) {
    if (ids.has(item.id)) item.installed = true;
  }
  if (app.drawerOpen && ids.has(modId)) renderCatalog();
}

document.addEventListener("click", (event) => {
  const tab = event.target.closest(".tab");
  if (tab) selectTab(tab.dataset.tab);
});

$("#drawer-backdrop").addEventListener("click", closeDrawer);
$("#catalog-search").addEventListener("input", () => {
  clearTimeout(app.searchTimer);
  if (app.catalog.source === "offline") renderCatalog();  // katalog lokalny filtrujemy od razu
  app.searchTimer = setTimeout(loadCatalog, 350);
});
$("#create-form").addEventListener("submit", submitCreate);
$("#create-form").addEventListener("input", updatePreview);
$("#delete-form").addEventListener("submit", submitDelete);
$("#restore-form").addEventListener("submit", submitRestore);
$("#import-input").addEventListener("change", (event) => uploadImport(event.target.files[0]));

$("#panel-custom").addEventListener("submit", async (event) => {
  event.preventDefault();
  const pack = currentPack();
  const form = event.target;
  const fields = Object.fromEntries(new FormData(form));
  const result = await act("add_custom_mod", { modpack_id: pack.id, ...fields },
    { onError: (error) => showFormError("#custom-error", error) });
  if (result) {
    app.lastAdded = fields.mod_id.trim();
    renderMain();
    resetCustomForm(pack);
  }
});

document.addEventListener("keydown", (event) => {
  if (event.key !== "Escape") return;
  if (!$("#pack-menu").hidden) return closeMenu();
  if (app.drawerOpen && !document.querySelector("dialog[open]")) closeDrawer();
});

// ---------- start ----------

(async function start() {
  try { app.selected = localStorage.getItem("selected") || null; } catch { /* nic */ }
  const result = await call("state");
  if (!result.ok) {
    $("#main").innerHTML = `<div class="empty"><h1 class="empty-title">Nie udało się wczytać danych</h1><p class="empty-text">${esc(result.error)}</p></div>`;
    return;
  }
  const { ok, ...state } = result;
  setState(state);
})();
