/* Xianxia Life — frontend. Talks to the Python backend through /api/*.
   Karma is intentionally never requested nor rendered: the server does not expose it. */

const API = {
  state: "/api/state",
  newGame: "/api/new",
  action: "/api/action",
  ageUp: "/api/age-up",
  event: "/api/event",
  breakthrough: "/api/breakthrough",
  bagUse: "/api/bag/use",
  marketBuy: "/api/market/buy",
};

const DEFAULT_CAPTION = "Angin malam, dan jalan yang belum dipilih.";

const el = (id) => document.getElementById(id);
const state = { setup: null, game: null, busy: false };

/* ---------- network ---------- */
async function api(path, body) {
  const options = { method: body === undefined ? "GET" : "POST", headers: {} };
  if (body !== undefined) {
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }
  const response = await fetch(path, options);
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.error || "Permintaan gagal (" + response.status + ")");
  }
  return data;
}

function toast(message) {
  const box = el("toast");
  box.textContent = message;
  box.classList.remove("hidden");
  clearTimeout(toast._timer);
  toast._timer = setTimeout(() => box.classList.add("hidden"), 2600);
}

/* ---------- rendering ---------- */
function pct(value, max) {
  if (!max || max <= 0) return 0;
  return Math.max(0, Math.min(100, Math.round((value / max) * 100)));
}

function renderHud(player) {
  el("hud-name").textContent = player.name;
  el("hud-realm").textContent = player.realm;
  el("hud-age").textContent = player.age + " tahun";
  el("hud-root").textContent = "Root " + player.root;
  el("hud-location").textContent = player.location;

  const s = player.stats;
  el("hud-health").textContent = s.health + "/" + s.max_health;
  el("hud-qi").textContent = s.qi + "/" + s.max_qi;
  el("hud-sanity").textContent = s.sanity + "/100";
  el("hud-wealth").textContent = String(s.wealth);

  el("bar-health").style.width = pct(s.health, s.max_health) + "%";
  el("bar-qi").style.width = pct(s.qi, s.max_qi) + "%";
  el("bar-sanity").style.width = pct(s.sanity, 100) + "%";
}

function entryClass(line) {
  if (line.startsWith("[Event]")) return "entry entry-prose";
  if (line.startsWith("[Sekte]")) return "entry entry-sekte";
  if (line.startsWith("[Pasar]")) return "entry entry-market";
  if (line.includes("Perjalanan berakhir") || line.includes("TUBUH")) return "entry entry-death";
  return "entry entry-system";
}

function renderLine(line) {
  const wrapper = document.createElement("div");
  wrapper.className = entryClass(line);

  if (line.startsWith("[Event]")) {
    const label = document.createElement("span");
    label.className = "label";
    label.textContent = "Event";
    const body = document.createElement("span");
    body.textContent = line.replace("[Event] ", "");
    wrapper.append(label, body);
    return wrapper;
  }
  if (line.startsWith("[Sistem] ")) {
    wrapper.textContent = line.replace("[Sistem] ", "");
    return wrapper;
  }
  wrapper.textContent = line;
  return wrapper;
}

function renderLog(lines, append) {
  const box = el("log");
  if (!append) box.innerHTML = "";
  const fragment = document.createDocumentFragment();
  lines.forEach((line) => {
    if (!line) return;
    fragment.appendChild(renderLine(line));
  });
  box.appendChild(fragment);

  // Keep the transcript short: an endless log buries the current event.
  const entries = [...box.querySelectorAll(".entry")];
  const maxEntries = document.body.classList.contains("has-choices") ? 7 : 18;
  if (entries.length > maxEntries) {
    entries.slice(0, entries.length - maxEntries).forEach((node) => node.remove());
  }

  // An event's prose is opened at its first line; ordinary notifications scroll to the end.
  const proseEntries = box.querySelectorAll(".entry-prose");
  const prose = proseEntries.length ? proseEntries[proseEntries.length - 1] : null;
  requestAnimationFrame(() => {
    if (prose && document.body.classList.contains("has-choices")) {
      box.scrollTop = Math.max(0, prose.offsetTop - box.offsetTop - 8);
    } else {
      box.scrollTop = box.scrollHeight;
    }
  });
}

function setArt(payload) {
  const img = el("art-img");
  const fallback = el("art-fallback");
  const caption = el("art-caption");
  const tag = el("art-tag");
  const event = payload && payload.event;

  img.hidden = true;
  img.removeAttribute("src");
  fallback.hidden = false;
  tag.classList.add("hidden");
  caption.textContent = event ? "" : DEFAULT_CAPTION;
  caption.style.display = event ? "none" : "block";

  if (!event) return;

  tag.textContent = "Event";
  tag.classList.remove("hidden");

  // Art may not be rendered yet. Every event image lives under /media/events/<id>.png,
  // so a missing file (404) simply leaves the CSS gradient in place.
  img.onerror = () => {
    img.hidden = true;
    fallback.hidden = false;
  };
  img.onload = () => {
    img.hidden = false;
    fallback.hidden = true;
  };
  img.alt = event.text.slice(0, 80);
  img.src = event.image_url || "/media/events/" + event.id + ".png";
}

function renderChoices(event) {
  const panel = el("choices");
  const list = el("choice-list");
  list.innerHTML = "";
  if (!event) {
    panel.classList.add("hidden");
    document.body.classList.remove("has-choices");
    return;
  }
  event.choices.forEach((choice) => {
    const button = document.createElement("button");
    button.className = "choice";
    button.textContent = choice.label;
    button.addEventListener("click", () => resolveEvent(choice.key));
    list.appendChild(button);
  });
  panel.classList.remove("hidden");
  document.body.classList.add("has-choices");
}

function applyPayload(payload, options = {}) {
  state.game = payload;
  if (payload.needs_setup) {
    showSetup(payload);
    return;
  }
  el("setup").classList.add("hidden");
  el("game").classList.remove("hidden");
  renderHud(payload.player);
  renderChoices(payload.event);
  if (options.art !== false) setArt(payload);
  if (payload.log) renderLog(payload.log, options.append === true);
  if (payload.breakthrough && !payload.event) offerBreakthrough();
  if (!payload.player.alive) renderDeath(payload.player);
}

function renderDeath(player) {
  const dock = el("dock");
  dock.querySelectorAll("button").forEach((button) => {
    button.disabled = true;
  });
  const box = el("log");
  const card = document.createElement("div");
  card.className = "entry entry-death";
  const title = document.createElement("strong");
  title.textContent =
    player.status === "insane" ? "KEWARASAN TELAH PATAH" : "TUBUH INI TELAH DINGIN";
  const body = document.createElement("p");
  body.style.margin = "10px 0 0";
  body.textContent =
    player.status === "insane"
      ? "Kau masih bernapas, tapi matamu menatap sesuatu yang tidak ada di ruangan ini."
      : "Nama " + player.name + " akan terlupakan sebelum musim berganti. Kau berhenti di " + player.realm + ".";
  const restart = document.createElement("button");
  restart.className = "btn btn-ghost btn-block";
  restart.style.marginTop = "14px";
  restart.textContent = "Mulai kehidupan baru";
  restart.addEventListener("click", () => {
    el("setup").classList.remove("hidden");
    el("game").classList.add("hidden");
    dock.querySelectorAll("button").forEach((button) => {
      button.disabled = false;
    });
  });
  card.append(title, body, restart);
  box.appendChild(card);
  box.scrollTop = box.scrollHeight;
}

/* ---------- flows ---------- */
async function resolveEvent(choiceKey) {
  if (state.busy) return;
  state.busy = true;
  try {
    const payload = await api(API.event, { choice: choiceKey });
    applyPayload(payload, { append: true });
    setArt(payload);
  } catch (error) {
    toast(error.message);
  } finally {
    state.busy = false;
  }
}

async function performAction(action) {
  if (state.busy) return;
  state.busy = true;
  try {
    const path = action === "age_up" ? API.ageUp : API.action;
    const payload = await api(path, action === "age_up" ? {} : { action });
    applyPayload(payload, { append: true });
    setArt(payload);
  } catch (error) {
    toast(error.message);
  } finally {
    state.busy = false;
  }
}

async function offerBreakthrough() {
  const accepted = window.confirm("Qi-mu sudah memenuhi syarat. Coba breakthrough sekarang?");
  if (!accepted) return;
  try {
    const payload = await api(API.breakthrough, {});
    applyPayload(payload, { append: true });
  } catch (error) {
    toast(error.message);
  }
}

/* ---------- sheets ---------- */
function openSheet(title) {
  el("sheet-title").textContent = title;
  el("sheet").classList.remove("hidden");
}

function closeSheet() {
  el("sheet").classList.add("hidden");
}

function renderFreeActions(payload) {
  const body = el("sheet-body");
  body.innerHTML = "";
  payload.free_actions.forEach((action) => {
    const row = document.createElement("button");
    row.className = "row-item";
    const meta = document.createElement("span");
    meta.className = "meta";
    const name = document.createElement("strong");
    name.textContent = action.label;
    const hint = document.createElement("em");
    hint.textContent = action.hint;
    meta.append(name, hint);
    row.appendChild(meta);
    row.addEventListener("click", () => {
      closeSheet();
      performAction(action.key);
    });
    body.appendChild(row);
  });

  const market = document.createElement("button");
  market.className = "row-item";
  market.innerHTML = '<span class="meta"><strong>Beli di Pasar</strong><em>pil dengan Batu Spiritual</em></span><span class="price">›</span>';
  market.addEventListener("click", () => openMarket(state.game));
  body.appendChild(market);

  openSheet("Aksi Bebas");
}

function renderBag(payload) {
  const body = el("sheet-body");
  body.innerHTML = "";
  const bag = payload.player.inventory.length ? payload.player.inventory : [];

  if (!bag.length) {
    const empty = document.createElement("p");
    empty.className = "row-empty";
    empty.textContent = "Tasmu kosong. Beli pil di pasar atau cari ramuan di lereng bukit.";
    body.appendChild(empty);
    openSheet("Tas");
    return;
  }

  bag.forEach((item) => {
    const row = document.createElement("button");
    row.className = "row-item";
    const meta = document.createElement("span");
    meta.className = "meta";
    const name = document.createElement("strong");
    name.textContent = item.label + (item.count > 1 ? " ×" + item.count : "");
    const hint = document.createElement("em");
    hint.textContent = item.consumable ? item.effect : "tidak bisa dikonsumsi";
    meta.append(name, hint);
    row.appendChild(meta);
    if (item.consumable) {
      row.addEventListener("click", () => useItem(item.id));
    } else {
      row.disabled = true;
      row.style.opacity = "0.55";
    }
    body.appendChild(row);
  });

  openSheet("Tas");
}

function openMarket(payload) {
  const body = el("sheet-body");
  body.innerHTML = "";
  const wealth = document.createElement("p");
  wealth.className = "row-empty";
  wealth.textContent = "Batu Spiritual: " + payload.player.stats.wealth;
  body.appendChild(wealth);

  payload.market.forEach((item) => {
    const row = document.createElement("button");
    row.className = "row-item";
    row.innerHTML =
      '<span class="meta"><strong></strong><em></em></span><span class="price"></span>';
    row.querySelector("strong").textContent = item.label;
    row.querySelector("em").textContent = item.effect;
    row.querySelector(".price").textContent = item.price + " Batu";
    row.addEventListener("click", () => buyItem(item.id));
    body.appendChild(row);
  });

  openSheet("Pasar");
}

async function useItem(itemId) {
  try {
    const payload = await api(API.bagUse, { item: itemId });
    closeSheet();
    applyPayload(payload, { append: true });
    setArt(payload);
  } catch (error) {
    toast(error.message);
  }
}

async function buyItem(itemId) {
  try {
    const payload = await api(API.marketBuy, { item: itemId });
    applyPayload(payload, { append: true });
    // Stay in the market so the player can buy several things in one visit.
    openMarket(payload);
  } catch (error) {
    toast(error.message);
  }
}

/* ---------- setup ---------- */
function showSetup(payload) {
  state.setup = payload;
  el("game").classList.add("hidden");
  el("setup").classList.remove("hidden");
  const row = el("setup-bg");
  const choices = payload.backgrounds || [];
  row.innerHTML = "";
  choices.forEach((choice, index) => {
    const button = document.createElement("button");
    button.className = "radio" + (index === 0 ? " active" : "");
    button.dataset.bg = choice.key;
    button.innerHTML = "<strong></strong><em></em>";
    button.querySelector("strong").textContent = choice.label;
    button.querySelector("em").textContent =
      choice.key === "Sect Disciple" ? "jatah pil tiap 10 tahun" : "bebas, tanpa jaring";
    button.addEventListener("click", () => {
      row.querySelectorAll(".radio").forEach((node) => node.classList.remove("active"));
      button.classList.add("active");
    });
    row.appendChild(button);
  });
}

async function startGame() {
  const name = el("setup-name").value.trim();
  const active = el("setup-bg").querySelector(".radio.active");
  const background = active ? active.dataset.bg : "Sect Disciple";
  if (!name) {
    toast("Isi nama karakter dulu.");
    return;
  }
  try {
    const payload = await api(API.newGame, { name, background });
    applyPayload(payload, { append: false });
  } catch (error) {
    toast(error.message);
  }
}

/* ---------- wiring ---------- */
function wire() {
  el("setup-start").addEventListener("click", startGame);
  el("setup-name").addEventListener("keydown", (event) => {
    if (event.key === "Enter") startGame();
  });

  document.querySelectorAll(".dock-btn").forEach((button) => {
    button.addEventListener("click", () => {
      if (state.busy || !state.game || state.game.needs_setup) return;
      if (button.dataset.act) performAction(button.dataset.act);
      if (button.dataset.open === "free") renderFreeActions(state.game);
      if (button.dataset.open === "bag") renderBag(state.game);
    });
  });

  document.querySelectorAll("[data-close]").forEach((node) => {
    node.addEventListener("click", closeSheet);
  });

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") closeSheet();
  });
}

async function boot() {
  wire();
  try {
    const payload = await api(API.state);
    applyPayload(payload, { append: false });
  } catch (error) {
    toast("Tidak bisa menghubungi server: " + error.message);
  }
}

boot();
