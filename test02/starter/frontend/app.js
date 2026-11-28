const state = {
  token: localStorage.getItem("padbook_token") || "",
  user: JSON.parse(localStorage.getItem("padbook_user") || "null"),
  tab: "catalog",
};

const $ = (id) => document.getElementById(id);

function flash(message, isError = false) {
  const el = $("flash");
  el.hidden = !message;
  el.textContent = message || "";
  el.style.borderColor = isError ? "#8b2e1a" : "var(--ink)";
}

async function api(path, opts = {}) {
  const headers = { ...(opts.headers || {}) };
  if (state.token) headers.Authorization = `Bearer ${state.token}`;
  if (opts.body && !headers["Content-Type"]) headers["Content-Type"] = "application/json";
  const res = await fetch("/api" + path, { ...opts, headers });
  const text = await res.text();
  let data = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = { detail: text };
  }
  if (!res.ok) {
    const err = new Error((data && data.detail) || res.statusText);
    err.status = res.status;
    throw err;
  }
  return data;
}

function saveSession() {
  if (state.token) {
    localStorage.setItem("padbook_token", state.token);
    localStorage.setItem("padbook_user", JSON.stringify(state.user));
  } else {
    localStorage.removeItem("padbook_token");
    localStorage.removeItem("padbook_user");
  }
}

function renderChrome() {
  const loggedIn = Boolean(state.user);
  $("login-view").classList.toggle("hidden", loggedIn);
  $("tabs").classList.toggle("hidden", !loggedIn);
  $("who").classList.toggle("hidden", !loggedIn);
  if (state.user) {
    $("who").innerHTML = `<strong>${state.user.name}</strong>${state.user.email}<br />${state.user.role}`;
    $("staff-tab").hidden = state.user.role !== "staff";
  }
  for (const panel of ["catalog", "shelf", "staff"]) {
    $(panel).classList.toggle("hidden", !loggedIn || state.tab !== panel);
  }
  document.querySelectorAll(".tabs [data-tab]").forEach((btn) => {
    btn.classList.toggle("on", btn.dataset.tab === state.tab);
  });
}

function tagFor(available, total) {
  if (available <= 0) return `<span class="tag out">${available} / ${total} left</span>`;
  if (available < total) return `<span class="tag hold">${available} / ${total} left</span>`;
  return `<span class="tag ok">${available} / ${total} left</span>`;
}

async function loadCatalog() {
  const pads = await api("/pads");
  $("catalog").innerHTML = `
    <h2>Pad map</h2>
    <p class="lede">Hold reserves a pad for fifteen minutes. Claim turns a hold into a stay, or takes a free pad.</p>
    <div class="grid cards">
      ${pads
        .map(
          (pad) => `
        <article class="item" data-id="${pad.id}">
          <h3>${pad.name}</h3>
          <div class="meta">${pad.category} · ${pad.stay_nights}-night stays</div>
          ${tagFor(pad.available, pad.total_quantity)}
          <div class="row-actions">
            <button data-act="hold">Hold</button>
            <button class="secondary" data-act="claim">Claim</button>
            <button class="ghost" data-act="wait">Waitlist</button>
          </div>
        </article>`
        )
        .join("")}
    </div>`;
}

function stayLine(stay) {
  const open = !stay.departed_at;
  return `
    <article class="item">
      <h3>${stay.pad_name || "Pad #" + stay.pad_id}</h3>
      <div class="meta">
        stay #${stay.id} · qty ${stay.quantity}<br />
        started ${stay.started_at} · due ${stay.due_at}
        ${stay.departed_at ? `<br />departed ${stay.departed_at}` : ""}
      </div>
      <span class="tag ${open ? "hold" : "ok"}">${open ? "on site" : "departed"}</span>
      ${open ? `<div class="row-actions"><button data-depart="${stay.id}">Depart</button></div>` : ""}
    </article>`;
}

async function loadShelf() {
  let holds = [];
  let stays = [];
  let holdErr = "";
  let stayErr = "";
  try {
    holds = await api("/me/holds");
  } catch (err) {
    holdErr = err.message;
  }
  try {
    stays = await api("/me/stays");
  } catch (err) {
    stayErr = err.message;
  }
  $("shelf").innerHTML = `
    <h2>My itinerary</h2>
    <h3>Holds</h3>
    ${holdErr ? `<p class="error">${holdErr}</p>` : ""}
    <div class="grid">
      ${(holds || [])
        .map(
          (h) => `
        <article class="item">
          <h3>${h.pad_name || "Pad #" + h.pad_id}</h3>
          <div class="meta">hold #${h.id} · qty ${h.quantity}<br />expires ${h.expires_at}${h.converted_stay_id ? `<br />converted to stay #${h.converted_stay_id}` : ""}</div>
          ${
            !h.converted_stay_id
              ? `<div class="row-actions"><button data-from-hold="${h.id}" data-pad="${h.pad_id}">Claim this hold</button></div>`
              : ""
          }
        </article>`
        )
        .join("") || "<p>No holds yet.</p>"}
    </div>
    <h3>Stays (current and past)</h3>
    ${stayErr ? `<p class="error">${stayErr}</p>` : ""}
    <div class="grid">${(stays || []).map(stayLine).join("") || "<p>No stays yet.</p>"}</div>`;
}

async function loadStaff() {
  try {
    const stays = await api("/staff/stays");
    $("staff").innerHTML = `
      <h2>All stays</h2>
      <div class="grid">${stays.map(stayLine).join("") || "<p>None.</p>"}</div>`;
  } catch (err) {
    $("staff").innerHTML = `<h2>All stays</h2><p class="error">${err.message}</p>`;
  }
}

async function refresh() {
  renderChrome();
  if (!state.user) return;
  flash("");
  try {
    if (state.tab === "catalog") await loadCatalog();
    if (state.tab === "shelf") await loadShelf();
    if (state.tab === "staff") await loadStaff();
  } catch (err) {
    if (err.status === 401) {
      state.token = "";
      state.user = null;
      saveSession();
      renderChrome();
      return;
    }
    flash(err.message, true);
  }
}

$("login-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  $("login-error").hidden = true;
  try {
    const data = await api("/auth/login", {
      method: "POST",
      body: JSON.stringify({
        email: $("email").value,
        password: $("password").value,
      }),
    });
    state.token = data.token;
    state.user = data.user;
    saveSession();
    state.tab = "catalog";
    await refresh();
  } catch (err) {
    $("login-error").hidden = false;
    $("login-error").textContent = err.message;
  }
});

$("logout").addEventListener("click", () => {
  state.token = "";
  state.user = null;
  saveSession();
  renderChrome();
});

$("tabs").addEventListener("click", (event) => {
  const tab = event.target.dataset.tab;
  if (!tab) return;
  state.tab = tab;
  refresh();
});

document.body.addEventListener("click", async (event) => {
  const actBtn = event.target.closest("[data-act]");
  const dep = event.target.closest("[data-depart]");
  const fromHold = event.target.closest("[data-from-hold]");
  try {
    if (actBtn) {
      const id = Number(actBtn.closest("[data-id]").dataset.id);
      const act = actBtn.dataset.act;
      if (act === "hold") await api("/holds", { method: "POST", body: JSON.stringify({ pad_id: id }) });
      if (act === "claim") await api("/stays", { method: "POST", body: JSON.stringify({ pad_id: id }) });
      if (act === "wait") await api(`/pads/${id}/waitlist`, { method: "POST" });
      flash(act === "hold" ? "Hold placed." : act === "claim" ? "Claimed." : "Joined waitlist.");
      await refresh();
    }
    if (dep) {
      await api(`/stays/${dep.dataset.depart}/depart`, { method: "POST" });
      flash("Departed.");
      await refresh();
    }
    if (fromHold) {
      await api("/stays", {
        method: "POST",
        body: JSON.stringify({
          pad_id: Number(fromHold.dataset.pad),
          hold_id: Number(fromHold.dataset.fromHold),
        }),
      });
      flash("Claimed from hold.");
      await refresh();
    }
  } catch (err) {
    flash(err.message, true);
  }
});

refresh();
