(() => {
const view = document.getElementById("view");
const $ = (s, el = view) => el.querySelector(s);
const $$ = (s, el = view) => [...el.querySelectorAll(s)];
const esc = v => String(v ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const money = n => (n < 0 ? "−" : "") + "Rs " + Math.round(Math.abs(n)).toLocaleString("en-PK");
const day = d => new Date(d + "T00:00:00").toLocaleDateString("en-GB", {day:"2-digit", month:"short", year:"numeric"});
const icon = n => `<i data-lucide="${n}" aria-hidden="true"></i>`;
const icons = () => window.lucide && lucide.createIcons();

let state, matches, alerts;
let txFilter = { q:"", cat:"", sort:"date", dir:-1 };
let matchTab = "all";

/* ---------- Matching and discrepancy rules (demo; backend replaces this) ---------- */
function analyse() {
  const used = new Set(), seen = new Map();
  const norm = s => s.toLowerCase().trim();
  const near = (a, b) => Math.abs(new Date(a) - new Date(b)) <= 7 * 864e5;
  matches = state.invoices.map(inv => {
    const key = norm(inv.invoice_number) + "|" + norm(inv.supplier_name);
    if (seen.has(key)) return { inv, tx:null, status:"duplicate" };
    seen.set(key, inv);
    const pool = state.transactions.filter(t => !used.has(t.id) && t.amount < 0 && near(t.date, inv.invoice_date)
      && norm(t.description).includes(norm(inv.supplier_name)));
    const tx = pool.find(t => Math.abs(t.amount) === inv.total_amount) || pool[0] || null;
    if (!tx) return { inv, tx, status:"missing" };
    used.add(tx.id);
    return { inv, tx, status: Math.abs(tx.amount) === inv.total_amount ? "matched" : "amount" };
  });
  matches.forEach(m => {
    const d = state.decisions[m.inv.id];
    if (d === "confirmed") m.status = "matched";
    if (d === "rejected") m.status = "missing", m.tx = null;
  });
  alerts = matches.filter(m => m.status !== "matched").map(m => {
    const i = m.inv;
    const info = {
      amount: ["Amount does not match", m.tx && `${i.supplier_name}: invoice ${money(i.total_amount)}, bank ${money(-m.tx.amount)}. Difference ${money(Math.abs(Math.abs(m.tx.amount) - i.total_amount))}.`, "high", "circle-alert"],
      missing: ["No bank transaction found", `${i.supplier_name}: ${i.invoice_number} for ${money(i.total_amount)} has no matching payment within 7 days.`, "medium", "search-x"],
      duplicate: ["Possible duplicate invoice", `${i.supplier_name}: ${i.invoice_number} was uploaded more than once.`, "medium", "copy"]
    }[m.status];
    return { id:`${m.status}:${i.id}`, title:info[0], text:info[1], level:info[2], icon:info[3] };
  }).filter(a => !state.reviewed.includes(a.id));
}

const STATUS = {
  matched:["ok","circle-check","Matched"], amount:["bad","circle-alert","Amount differs"],
  missing:["warn","search-x","No payment found"], duplicate:["warn","copy","Duplicate"]
};
const tag = s => `<span class="tag ${STATUS[s][0]}">${icon(STATUS[s][1])}${STATUS[s][2]}</span>`;

function toast(msg, ic = "circle-check") {
  const t = document.createElement("div");
  t.className = "toast"; t.innerHTML = icon(ic) + `<span>${esc(msg)}</span>`;
  document.getElementById("toasts").append(t); icons();
  setTimeout(() => t.remove(), 3500);
}

async function refresh() {
  state = await API.getAll(); analyse();
  document.getElementById("alertCount").textContent = alerts.length || "";
}

/* ---------- Shared blocks ---------- */
function totals() {
  const inc = state.transactions.filter(t => t.amount > 0).reduce((s,t) => s + t.amount, 0);
  const exp = state.transactions.filter(t => t.amount < 0).reduce((s,t) => s - t.amount, 0);
  return { inc, exp };
}
function totalsStrip() {
  const { inc, exp } = totals();
  return `<section class="totals" aria-label="Totals">${[
    ["trending-up","Total income",inc,money],["trending-down","Total expenses",exp,money],
    ["wallet","Net balance",inc-exp,money],["receipt-text","Invoice records",state.invoices.length,String]
  ].map(([ic,label,v,f]) => `<div class="total"><div>${icon(ic)}${label}</div><strong data-count="${v}" data-money="${f===money}">${f(v)}</strong></div>`).join("")}</section>`;
}
function countUp() {
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  $$("[data-count]").forEach(el => {
    const end = +el.dataset.count, start = performance.now();
    const f = el.dataset.money === "true" ? money : v => String(Math.round(v));
    const step = now => { const p = Math.min(1, (now - start) / 900); el.textContent = f(end * (1 - (1-p)**3)); if (p < 1) requestAnimationFrame(step); };
    requestAnimationFrame(step);
  });
}
function monthlyChart() {
  const months = {};
  state.transactions.forEach(t => {
    const m = months[t.date.slice(0,7)] ||= { i:0, e:0 };
    t.amount > 0 ? m.i += t.amount : m.e -= t.amount;
  });
  const keys = Object.keys(months).sort().slice(-6);
  const max = Math.max(1, ...keys.flatMap(k => [months[k].i, months[k].e]));
  return `<div class="panel-head"><h2>Income and expenses</h2><div class="legend"><span><i></i>Income</span><span><i class="out"></i>Expenses</span></div></div>
  <div class="bars" style="--n:${keys.length || 1}">${keys.map(k => {
    const name = new Date(k + "-01T00:00:00").toLocaleDateString("en-GB",{month:"short"});
    return `<div class="bar-col"><div class="bar-pair">
      <div class="bar" style="height:${months[k].i/max*100}%" title="${name} income ${money(months[k].i)}"></div>
      <div class="bar out" style="height:${months[k].e/max*100}%" title="${name} expenses ${money(months[k].e)}"></div></div>${name}</div>`;
  }).join("")}</div>`;
}
function categoryBars() {
  const sums = {};
  state.transactions.filter(t => t.amount < 0).forEach(t => sums[t.category] = (sums[t.category] || 0) - t.amount);
  const list = Object.entries(sums).sort((a,b) => b[1]-a[1]);
  const max = list[0]?.[1] || 1;
  return `<div class="panel-head"><h2>Spending by category</h2></div>` + (list.map(([c,v]) =>
    `<div class="cat"><div><span>${esc(c)}</span><b class="num">${money(v)}</b></div><div class="track"><span style="width:${v/max*100}%"></span></div></div>`).join("") || `<p class="empty">No expenses yet.</p>`);
}
function txTable(rows, editable) {
  if (!rows.length) return `<p class="empty">No transactions match. Change the search or add a transaction.</p>`;
  const head = (key, label, cls="") => editable
    ? `<th class="${cls}" ${txFilter.sort===key?`aria-sort="${txFilter.dir>0?"ascending":"descending"}"`:""}><button data-sort="${key}">${label}${icon("arrow-up-down")}</button></th>`
    : `<th class="${cls}">${label}</th>`;
  return `<table class="cards"><thead><tr>${head("date","Date")}${head("description","Description")}<th>Category</th>${head("amount","Amount","r")}</tr></thead><tbody>${rows.map(t => `<tr>
    <td data-label="Date" class="num">${day(t.date)}</td><td data-label="Description">${esc(t.description)}</td>
    <td data-label="Category">${editable ? `<select data-cat="${esc(t.id)}" aria-label="Category for ${esc(t.description)}">${CATEGORIES.map(c => `<option ${c===t.category?"selected":""}>${c}</option>`).join("")}</select>` : esc(t.category)}</td>
    <td data-label="Amount" class="r num">${money(t.amount)}</td></tr>`).join("")}</tbody></table>`;
}
function invoiceTable() {
  return `<table class="cards"><thead><tr><th>Invoice</th><th>Supplier</th><th>Date</th><th class="r">Tax</th><th class="r">Total</th><th>Status</th></tr></thead><tbody>${[...matches].reverse().map(({inv:i,status}) => `<tr>
    <td data-label="Invoice">${esc(i.invoice_number)}</td><td data-label="Supplier">${esc(i.supplier_name)}</td>
    <td data-label="Date" class="num">${day(i.invoice_date)}</td><td data-label="Tax" class="r num">${money(i.tax_amount)}</td>
    <td data-label="Total" class="r num">${money(i.total_amount)}</td><td data-label="Status">${tag(status)}</td></tr>`).join("")}</tbody></table>`;
}

/* ---------- Pages ---------- */
const pages = {
  dashboard: { title:"Dashboard", render() {
    const ok = matches.filter(m => m.status === "matched").length;
    const shown = [...matches.filter(m => m.status !== "matched").slice(0,2), ...matches.filter(m => m.status === "matched").slice(0,2)];
    view.innerHTML = `<div class="stack">
      <section class="hero">
        <div><h2>${ok} of ${matches.length} invoices match your bank records</h2>
          <p>${alerts.length ? `${alerts.length} ${alerts.length===1?"item needs":"items need"} your review before the books are clean.` : "Nothing is waiting for review."}</p>
          <a class="btn" href="#${alerts.length?"alerts":"matching"}">${icon("scan-search")}${alerts.length?"Review alerts":"See matches"}</a></div>
        <div class="bridge" aria-label="Sample of invoice to bank matches">${shown.map(m => `<div class="thread ${m.status==="matched"?"":"bad"}">
          <div class="slip"><span>${esc(m.inv.supplier_name)}</span><b>${money(m.inv.total_amount)}</b></div><div class="wire"></div>
          ${m.tx ? `<div class="slip"><span>Bank, ${day(m.tx.date)}</span><b>${money(-m.tx.amount)}</b></div>` : `<div class="slip none"><span>${STATUS[m.status][2]}</span><b>${esc(m.inv.invoice_number)}</b></div>`}</div>`).join("")}</div>
      </section>
      ${totalsStrip()}
      <div class="two"><section class="panel">${monthlyChart()}</section><section class="panel">${categoryBars()}</section></div>
      <section class="panel"><div class="panel-head"><h2>Recent transactions</h2><a class="btn sm" href="#transactions">View all</a></div>
        ${txTable([...state.transactions].sort((a,b)=>b.date.localeCompare(a.date)).slice(0,5), false)}</section></div>`;
    countUp();
  }},

  upload: { title:"Invoices", render() {
    view.innerHTML = `<div class="stack">
      <section class="panel"><div class="panel-head"><h2>Upload an invoice</h2></div>
        <label class="drop" id="drop">${icon("cloud-upload")}<h3>Drop a file here or click to choose</h3>
          <span class="muted">PDF, JPG or PNG, up to 10 MB</span><input type="file" id="file" accept=".pdf,.jpg,.jpeg,.png"></label>
        <span class="field-error" id="fileError" role="alert"></span><div id="result"></div></section>
      <section class="panel"><div class="panel-head"><h2>Invoice records</h2></div>${invoiceTable()}</section></div>`;
    const drop = $("#drop"), input = $("#file");
    input.onchange = () => handleFile(input.files[0]);
    ["dragenter","dragover"].forEach(e => drop.addEventListener(e, ev => { ev.preventDefault(); drop.classList.add("over"); }));
    ["dragleave","drop"].forEach(e => drop.addEventListener(e, ev => { ev.preventDefault(); drop.classList.remove("over"); }));
    drop.addEventListener("drop", ev => handleFile(ev.dataTransfer.files[0]));
  }},

  transactions: { title:"Transactions", render() {
    view.innerHTML = `<div class="stack">
      <section class="panel"><div class="panel-head"><h2>Add a transaction</h2>
        <label class="btn sm">${icon("file-spreadsheet")}Import bank CSV<input type="file" id="csv" accept=".csv" hidden></label></div>
        <form id="txForm" class="form-grid" novalidate>
          <label>Date<input type="date" name="date" required></label>
          <label>Description<input name="description" required maxlength="100"></label>
          <label>Amount in Rs (minus for expense)<input type="number" name="amount" step="0.01" required></label>
          <label>Category<select name="category">${CATEGORIES.map(c=>`<option>${c}</option>`).join("")}</select></label>
          <span class="field-error" id="txError" role="alert"></span>
          <div class="form-actions"><button class="btn primary">${icon("plus")}Add transaction</button></div>
        </form></section>
      <section class="panel"><div class="filters">
        <input type="search" id="q" placeholder="Search description" aria-label="Search description" value="${esc(txFilter.q)}">
        <select id="cat" aria-label="Filter by category"><option value="">All categories</option>${CATEGORIES.map(c=>`<option ${c===txFilter.cat?"selected":""}>${c}</option>`).join("")}</select></div>
        <div id="rows"></div></section></div>`;
    const draw = () => {
      const { q, cat, sort, dir } = txFilter;
      const rows = state.transactions.filter(t => t.description.toLowerCase().includes(q.toLowerCase()) && (!cat || t.category === cat))
        .sort((a,b) => (sort === "amount" ? a.amount - b.amount : String(a[sort]).localeCompare(String(b[sort]))) * dir);
      $("#rows").innerHTML = txTable(rows, true);
      $$("[data-sort]").forEach(b => b.onclick = () => {
        txFilter.dir = txFilter.sort === b.dataset.sort ? -txFilter.dir : 1; txFilter.sort = b.dataset.sort; draw();
      });
      $$("[data-cat]").forEach(s => s.onchange = () => run(async () => {
        await API.setCategory(s.dataset.cat, s.value); await refresh(); toast("Category saved");
      }));
      icons();
    };
    $("#q").oninput = e => { txFilter.q = e.target.value; draw(); };
    $("#cat").onchange = e => { txFilter.cat = e.target.value; draw(); };
    $("#txForm").onsubmit = e => {
      e.preventDefault();
      const d = Object.fromEntries(new FormData(e.target)); d.amount = Number(d.amount); d.description = d.description.trim();
      if (!d.date || !d.description || !d.amount) return $("#txError").textContent = "Enter a date, a description and an amount that is not zero.";
      run(async () => { await API.addTransactions([d]); await refresh(); render(); toast("Transaction added"); });
    };
    $("#csv").onchange = e => {
      importCSV(e.target.files[0]);
      e.target.value = "";
    };
    draw();
  }},

  matching: { title:"Matching", render() {
    const list = matches.filter(m => matchTab === "all" || (matchTab === "matched") === (m.status === "matched"));
    view.innerHTML = `<div class="stack">
      <div class="tabs" role="group" aria-label="Filter matches">${[["all","All"],["matched","Matched"],["review","Needs review"]].map(([k,l]) => `<button class="btn sm" data-tab="${k}" aria-pressed="${matchTab===k}">${l}</button>`).join("")}</div>
      ${list.map(m => `<article class="panel pair">
        <div><h3>${esc(m.inv.supplier_name)}</h3><span class="muted">${esc(m.inv.invoice_number)}, ${day(m.inv.invoice_date)}</span><div class="num"><b>${money(m.inv.total_amount)}</b></div></div>
        <div class="link">${tag(m.status)}</div>
        <div>${m.tx ? `<h3>${esc(m.tx.description)}</h3><span class="muted">Bank record, ${day(m.tx.date)}</span><div class="num"><b>${money(-m.tx.amount)}</b></div>` : `<span class="muted">No bank record linked</span>`}</div>
        <div class="actions">${m.tx && !state.decisions[m.inv.id] ? `
          <button class="btn sm" data-id="${esc(m.inv.id)}" data-d="confirmed">${icon("check")}Confirm</button>
          <button class="btn sm" data-id="${esc(m.inv.id)}" data-d="rejected">${icon("x")}Reject</button>` : state.decisions[m.inv.id] ? `<span class="muted">You ${esc(state.decisions[m.inv.id])} this</span>` : ""}</div>
      </article>`).join("") || `<p class="panel empty">No invoices in this view.</p>`}</div>`;
    $$("[data-tab]").forEach(b => b.onclick = () => { matchTab = b.dataset.tab; render(); });
    $$("[data-d]").forEach(b => b.onclick = () => run(async () => {
      await API.decide(b.dataset.id, b.dataset.d); await refresh(); render(); toast("Match " + b.dataset.d);
    }));
  }},

  alerts: { title:"Alerts", render() {
    view.innerHTML = `<div class="stack"><p class="muted">These are possible differences, not proof of fraud. Check each one before you act.</p>
      ${alerts.map(a => `<article class="panel alert ${a.level}"><div class="alert-icon">${icon(a.icon)}</div>
        <div class="alert-body"><h3>${a.title}</h3><p class="muted">${esc(a.text)}</p></div>
        <button class="btn sm" data-review="${esc(a.id)}" aria-label="Mark reviewed: ${esc(a.title)}">${icon("check")}Reviewed</button></article>`).join("")
      || `<div class="panel empty">${icon("shield-check")}<p>No open alerts. Upload an invoice to check it against the bank.</p></div>`}</div>`;
    $$("[data-review]").forEach(b => b.onclick = () => run(async () => {
      b.disabled = true; b.closest(".alert").classList.add("leaving");
      await API.reviewAlert(b.dataset.review);
      await new Promise(r => setTimeout(r, 300)); await refresh(); render(); toast("Marked as reviewed");
    }));
  }},

  reports: { title:"Reports", render() {
    view.innerHTML = `<div class="stack">
      <div class="tabs no-print"><button class="btn" id="exportTx">${icon("download")}Export transactions CSV</button>
        <button class="btn" id="exportAl">${icon("download")}Export discrepancy CSV</button>
        <button class="btn" id="print">${icon("printer")}Print report</button>
        ${CONFIG.USE_MOCK ? `<button class="btn" id="reset">${icon("rotate-ccw")}Reset demo data</button>` : ""}</div>
      ${totalsStrip()}
      <div class="two"><section class="panel">${monthlyChart()}</section><section class="panel">${categoryBars()}</section></div>
      <section class="panel"><div class="panel-head"><h2>Open discrepancies</h2></div>
        ${alerts.map(a => `<p style="padding:8px 0;border-bottom:1px solid var(--line)"><b>${a.title}.</b> ${esc(a.text)}</p>`).join("") || `<p class="muted">None.</p>`}</section></div>`;
    $("#exportTx").onclick = () => download("transactions.csv", [["date","description","amount","category"], ...state.transactions.map(t => [t.date,t.description,t.amount,t.category])]);
    $("#exportAl").onclick = () => download("discrepancies.csv", [["issue","details"], ...alerts.map(a => [a.title,a.text])]);
    $("#print").onclick = () => window.print();
    if ($("#reset")) $("#reset").onclick = () => { if (confirm("Reset all demo data?")) run(async () => { API.reset(); await refresh(); render(); toast("Demo data reset"); }); };
    countUp();
  }}
};

/* ---------- Upload flow ---------- */
function handleFile(file) {
  const err = $("#fileError"), out = $("#result");
  if (!file) return;
  err.textContent = "";
  if (!/\.(pdf|jpe?g|png)$/i.test(file.name)) return err.textContent = "This file type is not supported. Choose a PDF, JPG or PNG.";
  if (file.size > 10 * 1024 * 1024) return err.textContent = "This file is over 10 MB. Choose a smaller one.";
  out.innerHTML = `<div class="scan">Reading ${esc(file.name)}</div>`;
  run(async () => {
    let d;
    try { d = await API.extractInvoice(file); }
    catch (e) { out.innerHTML = ""; throw e; }
    if (!out.isConnected) return;
    const field = (name, label, type="text") => `<label>${label}<input name="${name}" type="${type}" value="${esc(d[name])}" ${type==="number"?'step="0.01" min="0"':""}></label>`;
    out.innerHTML = `${CONFIG.USE_MOCK ? `<div class="notice">${icon("info")}<span>Demo mode: these are sample values, not read from your file. Real values will come from the OCR backend.</span></div>` : `<p class="muted" style="margin:14px 0">Check every field before saving.</p>`}
      <form id="invForm" class="form-grid" novalidate>
        ${field("invoice_number","Invoice number")}${field("invoice_date","Invoice date","date")}
        ${field("supplier_name","Supplier name")}${field("payment_info","Payment information")}
        ${field("total_amount","Total amount (Rs)","number")}${field("tax_amount","Tax amount (Rs)","number")}
        <span class="field-error" id="invError" role="alert" style="grid-column:1/-1"></span>
        <div class="form-actions"><button class="btn primary">${icon("save")}Save invoice</button><button type="button" class="btn" id="cancel">Discard</button></div></form>`;
    icons();
    $("#cancel").onclick = () => render();
    $("#invForm").onsubmit = e => {
      e.preventDefault();
      const v = Object.fromEntries(new FormData(e.target));
      v.total_amount = Number(v.total_amount); v.tax_amount = Number(v.tax_amount);
      const problem = !v.invoice_number.trim() ? ["invoice_number","Enter the invoice number."]
        : !v.invoice_date ? ["invoice_date","Choose the invoice date."]
        : !v.supplier_name.trim() ? ["supplier_name","Enter the supplier name."]
        : !(v.total_amount > 0) ? ["total_amount","Total amount must be more than zero."]
        : (v.tax_amount < 0 || v.tax_amount > v.total_amount) ? ["tax_amount","Tax must be between zero and the total."] : null;
      $$("input", e.target).forEach(i => i.removeAttribute("aria-invalid"));
      if (problem) { $("#invError").textContent = problem[1]; const i = e.target.elements[problem[0]]; i.setAttribute("aria-invalid","true"); i.focus(); return; }
      e.submitter && (e.submitter.disabled = true);
      run(async () => { await API.saveInvoice(v); await refresh(); render(); toast("Invoice saved"); });
    };
  });
}

/* ---------- CSV ---------- */
function parseCSV(text) {
  const rows = []; let row = [], cell = "", quoted = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (quoted) { if (c === '"' && text[i+1] === '"') cell += '"', i++; else if (c === '"') quoted = false; else cell += c; }
    else if (c === '"') quoted = true;
    else if (c === ",") row.push(cell), cell = "";
    else if (c === "\n") row.push(cell), rows.push(row), row = [], cell = "";
    else if (c !== "\r") cell += c;
  }
  if (cell || row.length) row.push(cell), rows.push(row);
  return rows;
}
function importCSV(file) {
  if (!file) return;
  run(async () => {
    const [head = [], ...body] = parseCSV((await file.text()).replace(/^\uFEFF/, ""));
    const col = n => head.findIndex(h => h.trim().toLowerCase() === n);
    const hasContractCols = ["transaction_id", "transaction_date", "description", "amount", "type"].every(n => col(n) >= 0);

    if (hasContractCols) {
      const res = await API.uploadTransactionsCSV(file);
      await refresh(); render();
      const inserted = res.inserted ?? res.imported ?? 0;
      const skipped = res.skipped ?? 0;
      toast(`${inserted} transactions imported${skipped ? `, ${skipped} skipped (duplicates or invalid)` : ""}`);
      return;
    }

    const [d, s, a, c] = ["date","description","amount","category"].map(col);
    if (d < 0 || s < 0 || a < 0) return toast("CSV needs transaction_id,transaction_date,description,amount,type (or date,description,amount)", "triangle-alert");
    const data = body.filter(r => r.some(x => x.trim()));
    const good = data.map(r => ({ date:(r[d]||"").trim(), description:(r[s]||"").trim(), amount:Number((r[a]||"").replace(/,/g,"")),
      category: CATEGORIES.includes(r[c]) ? r[c] : Number((r[a]||"").replace(/,/g,"")) > 0 ? "Income" : "Other expenses" }))
      .filter(t => /^\d{4}-\d{2}-\d{2}$/.test(t.date) && !isNaN(new Date(t.date)) && t.description && t.amount);
    if (!good.length) return toast("No valid rows. Use dates like 2026-12-24", "triangle-alert");
    const res = await API.addTransactions(good);
    await refresh(); render();
    const skipped = (data.length - good.length) + (res?.skipped || 0);
    toast(`${res?.inserted ?? good.length} transactions imported${skipped ? `, ${skipped} skipped` : ""}`);
  });
}
function download(name, rows) {
  // prefix formula-like text so spreadsheet apps do not execute it
  const cell = v => { let s = String(v); if (typeof v === "string" && /^[=+\-@]/.test(s)) s = "'" + s; return `"${s.replace(/"/g,'""')}"`; };
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([rows.map(r => r.map(cell).join(",")).join("\n")], {type:"text/csv"}));
  a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  toast("Downloaded " + name);
}

/* ---------- Router and shell ---------- */
async function run(fn) {
  try { await fn(); } catch (e) { console.error(e); toast("Could not complete. Check the server and try again.", "triangle-alert"); }
}
const current = () => pages[location.hash.slice(1)] ? location.hash.slice(1) : "dashboard";
function render() {
  const name = current();
  pages[name].render();
  document.getElementById("pageTitle").textContent = pages[name].title;
  document.title = pages[name].title + " | LedgerMind";
  document.querySelectorAll("#nav a").forEach(a => a.getAttribute("href") === "#" + name ? a.setAttribute("aria-current","page") : a.removeAttribute("aria-current"));
  icons();
}
function setNav(open) {
  document.body.classList.toggle("nav-open", open);
  document.getElementById("menuBtn").setAttribute("aria-expanded", open);
}
document.getElementById("menuBtn").onclick = () => setNav(true);
document.getElementById("scrim").onclick = () => setNav(false);
document.getElementById("nav").onclick = () => setNav(false);
addEventListener("keydown", e => e.key === "Escape" && setNav(false));
addEventListener("hashchange", () => {
  if (location.hash === "#view") return view.focus();
  render(); scrollTo(0,0); view.classList.remove("enter"); void view.offsetWidth; view.classList.add("enter");
});

const root = document.documentElement;
try { root.dataset.theme = localStorage.getItem("lm_theme") || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"); } catch (e) {}
document.getElementById("themeBtn").onclick = () => {
  root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
  try { localStorage.setItem("lm_theme", root.dataset.theme); } catch (e) {}
};
document.getElementById("modeNote").textContent = CONFIG.USE_MOCK ? "Demo mode with sample data" : "Connected to server";

run(async () => { await refresh(); render(); });
})();
