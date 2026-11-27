const state = {
  token: localStorage.getItem("nexloan_token") || "",
  user: JSON.parse(localStorage.getItem("nexloan_user") || "null"),
  tab: "catalog",
};

const $ = (id) => document.getElementById(id);

function flash(message, isError = false) {
  const el = $("flash");
  el.hidden = !message;
  el.textContent = message || "";
  el.style.borderColor = isError ? "var(--stamp)" : "var(--ink)";
}

function detailText(data, fallback) {
  const d = data && data.detail;
  if (typeof d === "string" && d) return d;
  if (Array.isArray(d)) {
    return d
      .map((e) => (e && (e.msg || e.message)) || JSON.stringify(e))
      .filter(Boolean)
      .join("; ");
  }
  if (d != null && typeof d === "object") return JSON.stringify(d);
  return fallback || "Request failed";
}

function apiErrorMessage(status, data, statusText) {
  const detail = detailText(data, statusText);
  if (status === 501) {
    if (!detail || detail === "Not implemented") {
      return "Not implemented yet (501).";
    }
    return `${detail} (501)`;
  }
  if (status === 409) {
    return detail ? `${detail} (409)` : "Conflict — that copy is no longer available (409).";
  }
  return detail;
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
    const err = new Error(apiErrorMessage(res.status, data, res.statusText));
    err.status = res.status;
    throw err;
  }
  return data;
}

function saveSession() {
  if (state.token) {
    localStorage.setItem("nexloan_token", state.token);
    localStorage.setItem("nexloan_user", JSON.stringify(state.user));
  } else {
    localStorage.removeItem("nexloan_token");
    localStorage.removeItem("nexloan_user");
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
  const items = await api("/items");
  $("catalog").innerHTML = `
    <h2>Catalog</h2>
    <p class="lede">Hold reserves a copy for ten minutes. Checkout turns a hold into a loan, or takes a free copy.</p>
    <div class="grid cards">
      ${items
        .map(
          (item) => `
        <article class="item" data-id="${item.id}">
          <h3>${item.name}</h3>
          <div class="meta">${item.category} · ${item.loan_days}-day loans</div>
          ${tagFor(item.available, item.total_quantity)}
          <div class="row-actions">
            <button data-act="hold">Hold</button>
            <button class="secondary" data-act="checkout">Check out</button>
            <button class="ghost" data-act="wait">Waitlist</button>
          </div>
        </article>`
        )
        .join("")}
    </div>`;
}

function loanLine(loan) {
  const open = !loan.returned_at;
  return `
    <article class="item">
      <h3>${loan.item_name || "Item #" + loan.item_id}</h3>
      <div class="meta">
        loan #${loan.id} · qty ${loan.quantity}<br />
        out ${loan.checked_out_at} · due ${loan.due_at}
        ${loan.returned_at ? `<br />returned ${loan.returned_at}` : ""}
      </div>
      <span class="tag ${open ? "hold" : "ok"}">${open ? "out" : "returned"}</span>
      ${open ? `<div class="row-actions"><button data-return="${loan.id}">Return</button></div>` : ""}
    </article>`;
}

async function loadShelf() {
  let holds = [];
  let loans = [];
  let holdErr = "";
  let loanErr = "";
  try {
    holds = await api("/me/holds");
  } catch (err) {
    holdErr = err.message;
  }
  try {
    loans = await api("/me/loans");
  } catch (err) {
    loanErr = err.message;
  }
  $("shelf").innerHTML = `
    <h2>My shelf</h2>
    <h3>Holds</h3>
    ${holdErr ? `<p class="error">${holdErr}</p>` : ""}
    <div class="grid">
      ${(holds || [])
        .map(
          (h) => `
        <article class="item">
          <h3>${h.item_name || "Item #" + h.item_id}</h3>
          <div class="meta">hold #${h.id} · qty ${h.quantity}<br />expires ${h.expires_at}${h.converted_loan_id ? `<br />converted to loan #${h.converted_loan_id}` : ""}</div>
          ${
            !h.converted_loan_id
              ? `<div class="row-actions"><button data-from-hold="${h.id}" data-item="${h.item_id}">Check out this hold</button></div>`
              : ""
          }
        </article>`
        )
        .join("") || "<p>No holds yet.</p>"}
    </div>
    <h3>Loans (current and past)</h3>
    ${loanErr ? `<p class="error">${loanErr}</p>` : ""}
    <div class="grid">${(loans || []).map(loanLine).join("") || "<p>No loans yet.</p>"}</div>`;
}

async function loadStaff() {
  try {
    const loans = await api("/staff/loans");
    $("staff").innerHTML = `
      <h2>All loans</h2>
      <div class="grid">${loans.map(loanLine).join("") || "<p>None.</p>"}</div>`;
  } catch (err) {
    $("staff").innerHTML = `<h2>All loans</h2><p class="error">${err.message}</p>`;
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
  const holdBtn = event.target.closest("[data-act]");
  const ret = event.target.closest("[data-return]");
  const fromHold = event.target.closest("[data-from-hold]");
  try {
    if (holdBtn) {
      const id = Number(holdBtn.closest("[data-id]").dataset.id);
      const act = holdBtn.dataset.act;
      let okMsg = "";
      let errMsg = "";
      if (act === "hold") {
        await api("/holds", { method: "POST", body: JSON.stringify({ item_id: id }) });
        okMsg = "Hold placed.";
      } else if (act === "checkout") {
        await api("/loans", { method: "POST", body: JSON.stringify({ item_id: id }) });
        okMsg = "Checked out.";
      } else if (act === "wait") {
        // Stretch: keep the button; 501 is expected until waitlist ships.
        try {
          await api(`/items/${id}/waitlist`, { method: "POST" });
          okMsg = "Joined waitlist.";
        } catch (err) {
          if (err.status === 501) {
            errMsg = err.message || "Waitlist is not enabled yet (501).";
          } else {
            throw err;
          }
        }
      }
      await refresh();
      if (errMsg) flash(errMsg, true);
      else if (okMsg) flash(okMsg);
    }
    if (ret) {
      await api(`/loans/${ret.dataset.return}/return`, { method: "POST" });
      await refresh();
      flash("Returned.");
    }
    if (fromHold) {
      await api("/loans", {
        method: "POST",
        body: JSON.stringify({
          item_id: Number(fromHold.dataset.item),
          hold_id: Number(fromHold.dataset.fromHold),
        }),
      });
      await refresh();
      flash("Checked out from hold.");
    }
  } catch (err) {
    flash(err.message, true);
    // 409: inventory changed under us — refresh so counts match the server.
    // 501: stretch/stub endpoints (e.g. waitlist) — keep the button, show the flash.
    if (err.status === 409 && state.user) {
      const msg = err.message;
      try {
        await refresh();
        flash(msg, true);
      } catch (_) {
        /* keep the conflict flash */
      }
    }
  }
});

refresh();
