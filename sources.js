/* INTEL-X — Data Sources page: add / test / edit / remove databases without code. */
(function () {
  "use strict";

  const $ = (id) => document.getElementById(id);
  const esc = (v) => String(v == null ? "" : v)
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

  let FIELDS = [];          // [{field,label,required}]
  let editingName = null;   // original name when editing
  let loaded = false;

  // ---------------------------------------------------------------- http
  async function call(method, path, body) {
    const headers = { "Content-Type": "application/json" };
    const pin = sessionStorage.getItem("intelx-admin-pin") || ($("src-pin") ? $("src-pin").value : "");
    if (pin) headers["X-Admin-Pin"] = pin;
    const res = await fetch(path, { method, headers, body: body ? JSON.stringify(body) : undefined });
    let data = null;
    try { data = await res.json(); } catch (e) { /* empty */ }
    if (!res.ok) throw new Error((data && data.detail) || res.statusText);
    return data;
  }

  function busy(msg) { $("src-busy").textContent = msg || ""; }

  // ---------------------------------------------------------------- list
  async function loadList() {
    $("src-list").innerHTML = '<p class="src-hint">Checking databases…</p>';
    try {
      const data = await call("GET", "/api/sources");
      FIELDS = data.fields || [];
      $("src-pin").classList.toggle("hidden", !data.pin_required);
      const errs = data.load_errors || [];
      $("src-errors").classList.toggle("hidden", !errs.length);
      $("src-errors").innerHTML = errs.map((e) => "⚠ " + esc(e)).join("<br>");
      renderList(data.sources || []);
    } catch (e) {
      $("src-list").innerHTML = `<div class="src-alert">Could not load sources: ${esc(e.message)}</div>`;
    }
  }

  function renderList(sources) {
    if (!sources.length) {
      $("src-list").innerHTML = '<p class="src-hint">No databases yet. Press “Add database”.</p>';
      return;
    }
    const rows = sources.map((s) => {
      const st = s.status;
      let dot = "off", msg = "Switched off";
      if (s.enabled && st) {
        dot = st.ok ? "ok" : "bad";
        msg = st.ok ? "Connected" : (st.error || ("Columns not found: " + (st.missing_columns || []).join(", ")));
      }
      const c = s.connection || {};
      const actions = s.editable
        ? `<button class="src-btn src-sm" data-act="edit" data-name="${esc(s.name)}">Edit</button>
           <button class="src-btn src-sm" data-act="toggle" data-name="${esc(s.name)}" data-on="${s.enabled ? 0 : 1}">${s.enabled ? "Switch off" : "Switch on"}</button>
           <button class="src-btn src-sm src-danger" data-act="remove" data-name="${esc(s.name)}">Remove</button>`
        : `<span class="src-hint" title="Defined in config.yaml — edit it there">config.yaml</span>`;
      return `<tr>
        <td><span class="src-dot src-${dot}" title="${esc(msg)}"></span></td>
        <td><b>${esc(s.name)}</b><div class="src-hint">${esc(s.description || "")}</div></td>
        <td>${esc(s.type.toUpperCase())}</td>
        <td>${esc(c.host || "")}${c.port ? ":" + esc(c.port) : ""}<div class="src-hint">${esc(c.database || "")} · ${esc(s.table)}</div></td>
        <td>${esc((s.use_in || []).join(", "))}</td>
        <td class="src-msg">${esc(msg)}</td>
        <td class="src-actions">${actions}</td></tr>`;
    }).join("");
    $("src-list").innerHTML = `<table class="src-table"><thead><tr><th></th><th>Name</th><th>Type</th>
      <th>Server · database · table</th><th>Used for</th><th>Status</th><th></th></tr></thead><tbody>${rows}</tbody></table>`;
    window.__intelxSources = sources;
  }

  // ---------------------------------------------------------------- form
  function spec() {
    const t = $("f-type").value;
    const conn = {
      host: $("f-host").value.trim(),
      port: $("f-port").value.trim() ? parseInt($("f-port").value.trim(), 10) : null,
      database: $("f-database").value.trim(),
      user: $("f-user").value.trim(),
      password: $("f-password").value,
    };
    if (t === "mssql") {
      conn.driver = $("f-driver").value.trim();
      conn.trusted_connection = $("f-trusted").checked;
      conn.trust_server_certificate = $("f-trustcert").checked;
    }
    const columns = {};
    document.querySelectorAll(".f-map").forEach((sel) => { if (sel.value) columns[sel.dataset.field] = sel.value; });
    return {
      name: $("f-name").value.trim(), type: t, connection: conn, table: $("f-table").value,
      columns, number_match: $("f-match").value, description: $("f-desc").value.trim(),
      use_in: Array.from(document.querySelectorAll(".f-use:checked")).map((x) => x.value),
      enabled: true, original_name: editingName,
    };
  }

  function typeChanged() {
    const t = $("f-type").value;
    document.querySelectorAll(".src-mssql").forEach((el) => el.classList.toggle("hidden", t !== "mssql"));
    const win = t === "mssql" && $("f-trusted").checked;
    document.querySelectorAll(".src-cred").forEach((el) => el.classList.toggle("hidden", win));
    $("f-host").placeholder = t === "mssql" ? "localhost or PC01\\SQLEXPRESS" : "localhost";
    invalidate();
  }

  function invalidate() { $("src-save").disabled = true; }

  function openForm(src) {
    editingName = src ? src.name : null;
    $("src-form-title").textContent = src ? `Edit database — ${src.name}` : "Add database";
    const c = (src && src.connection) || {};
    $("f-name").value = src ? src.name : "";
    $("f-type").value = src ? src.type : "mssql";
    $("f-host").value = c.host || "localhost";
    $("f-port").value = c.port || "";
    $("f-driver").value = c.driver || "ODBC Driver 18 for SQL Server";
    $("f-trusted").checked = !!c.trusted_connection;
    $("f-trustcert").checked = c.trust_server_certificate !== false;
    $("f-user").value = c.user || "";
    $("f-password").value = c.password || "";
    $("f-database").value = c.database || "";
    $("f-desc").value = (src && src.description) || "";
    $("f-match").value = (src && src.number_match) || "smart";
    const use = (src && src.use_in) || ["fetch", "network"];
    document.querySelectorAll(".f-use").forEach((x) => { x.checked = use.includes(x.value); });
    $("f-table").innerHTML = src ? `<option>${esc(src.table)}</option>` : '<option value="">— press Load tables —</option>';
    $("f-mapping").innerHTML = '<p class="src-hint">Load columns to see the mapping.</p>';
    $("src-test-out").innerHTML = "";
    typeChanged();
    $("src-form").classList.remove("hidden");
    $("src-form").scrollIntoView({ behavior: "smooth" });
    if (src) loadColumns(src.columns);
  }

  async function loadDatabases(ev) {
    ev.preventDefault();
    busy("Listing databases…");
    try {
      const d = await call("POST", "/api/sources/databases", spec());
      $("f-database-list").innerHTML = d.databases.map((n) => `<option value="${esc(n)}">`).join("");
      busy(`${d.databases.length} database(s) found — pick one in the Database box.`);
    } catch (e) { busy(""); showError(e); }
  }

  async function loadTables() {
    busy("Loading tables…");
    try {
      const d = await call("POST", "/api/sources/tables", spec());
      const cur = $("f-table").value;
      $("f-table").innerHTML = '<option value="">— choose table —</option>' +
        d.tables.map((t) => `<option ${t === cur ? "selected" : ""}>${esc(t)}</option>`).join("");
      busy(`${d.tables.length} table(s).`);
    } catch (e) { busy(""); showError(e); }
    invalidate();
  }

  async function loadColumns(existing) {
    if (!$("f-table").value) { showError(new Error("Choose a table first.")); return; }
    busy("Reading columns…");
    try {
      const d = await call("POST", "/api/sources/columns", spec());
      const chosen = existing && typeof existing === "object" && !existing.type ? existing : d.suggested;
      const opts = (sel) => '<option value="">— not in this table —</option>' + d.columns.map((c) =>
        `<option value="${esc(c.name)}" ${c.name === sel ? "selected" : ""}>${esc(c.name)} (${esc(c.type)})</option>`).join("");
      $("f-mapping").innerHTML = FIELDS.map((f) => `<label class="src-map-row">
          <span>${esc(f.label)}${f.required ? ' <b class="src-req">*</b>' : ""}</span>
          <select class="src-input f-map" data-field="${esc(f.field)}">${opts(chosen[f.field])}</select></label>`).join("");
      document.querySelectorAll(".f-map").forEach((s) => s.addEventListener("change", invalidate));
      busy(`${d.columns.length} columns. Matches were filled in automatically. Check them, then press Test.`);
    } catch (e) { busy(""); showError(e); }
    invalidate();
  }

  async function testSource() {
    busy("Testing…");
    $("src-test-out").innerHTML = "";
    try {
      const r = await call("POST", "/api/sources/test", spec());
      if (!r.ok) {
        const why = r.error || ("These columns were not found: " + (r.missing_columns || []).join(", "));
        $("src-test-out").innerHTML = `<div class="src-alert">✕ Test failed: ${esc(why)}</div>`;
        busy(""); invalidate(); return;
      }
      const cols = ["source", "wan_no", "event_id", "date", "calling_no_raw", "calling_no", "calling_country",
                    "called_no", "called_country", "category", "gist"];
      const rows = (r.sample || []).map((x) => "<tr>" + cols.map((k) => `<td>${esc(x[k])}</td>`).join("") + "</tr>").join("");
      $("src-test-out").innerHTML = `<div class="src-ok">✓ Connected. All mapped columns were found. Sample records as INTEL-X will see them:</div>
        <div class="src-scroll"><table class="src-table src-sample"><thead><tr>${cols.map((c) => `<th>${c}</th>`).join("")}</tr></thead>
        <tbody>${rows || '<tr><td colspan="11">Table is empty.</td></tr>'}</tbody></table></div>`;
      $("src-save").disabled = false;
      busy("");
    } catch (e) { busy(""); showError(e); invalidate(); }
  }

  async function save() {
    busy("Saving…");
    try {
      const r = await call("POST", "/api/sources", spec());
      busy("");
      $("src-test-out").innerHTML = `<div class="src-ok">✓ Saved to ${esc(r.file)}. It's in use now; no restart needed.</div>`;
      $("src-save").disabled = true;
      editingName = spec().name;
      loadList();
    } catch (e) { busy(""); showError(e); }
  }

  function showError(e) {
    $("src-test-out").innerHTML = `<div class="src-alert">✕ ${esc(e.message)}</div>`;
  }

  async function listAction(ev) {
    const b = ev.target.closest("button[data-act]");
    if (!b) return;
    const name = b.dataset.name;
    const src = (window.__intelxSources || []).find((s) => s.name === name);
    try {
      if (b.dataset.act === "edit") return openForm(src);
      if (b.dataset.act === "toggle") {
        await call("POST", `/api/sources/${encodeURIComponent(name)}/enabled`, { enabled: b.dataset.on === "1" });
      }
      if (b.dataset.act === "remove") {
        // two-click confirm instead of a browser dialog
        if (b.dataset.armed !== "1") { b.dataset.armed = "1"; b.textContent = "Click again to remove"; return; }
        await call("DELETE", `/api/sources/${encodeURIComponent(name)}`);
      }
      loadList();
    } catch (e) {
      $("src-errors").classList.remove("hidden");
      $("src-errors").textContent = "✕ " + e.message;
    }
  }

  // ---------------------------------------------------------------- init
  function init() {
    if (loaded || !$("page-sources")) return;
    loaded = true;
    const saved = sessionStorage.getItem("intelx-admin-pin");
    if (saved) $("src-pin").value = saved;
    $("src-pin").addEventListener("change", () => sessionStorage.setItem("intelx-admin-pin", $("src-pin").value));
    $("src-add").addEventListener("click", () => openForm(null));
    $("src-cancel").addEventListener("click", () => $("src-form").classList.add("hidden"));
    $("src-reload").addEventListener("click", async () => {
      try { await call("POST", "/api/sources/reload"); } catch (e) { /* shown by list */ }
      loadList();
    });
    $("f-type").addEventListener("change", typeChanged);
    $("f-trusted").addEventListener("change", typeChanged);
    ["f-host", "f-port", "f-database", "f-user", "f-password", "f-driver", "f-name", "f-table"]
      .forEach((id) => $(id).addEventListener("input", invalidate));
    $("f-table").addEventListener("change", () => loadColumns());
    $("src-load-dbs").addEventListener("click", loadDatabases);
    $("src-load-tables").addEventListener("click", loadTables);
    $("src-load-cols").addEventListener("click", () => loadColumns());
    $("src-test").addEventListener("click", testSource);
    $("src-save").addEventListener("click", save);
    $("src-list").addEventListener("click", listAction);
    loadList();
  }

  window.SourcesPage = { init, reload: loadList };
  document.addEventListener("click", (e) => { if (e.target.closest('[data-page="sources"]')) init(); });
  document.addEventListener("DOMContentLoaded", () => {
    const p = $("page-sources");
    if (p && p.offsetParent !== null) init();
  });
})();
