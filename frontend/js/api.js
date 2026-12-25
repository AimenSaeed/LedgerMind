/* All data goes through this file.
   Connected to LedgerMind FastAPI backend (backend/main.py).
   Set USE_MOCK = true to force offline demo mode, or false to use live FastAPI. */
const CONFIG = { USE_MOCK: false, BASE_URL: "http://127.0.0.1:8000/api" };

const API = (() => {
  const KEY = "ledgermind_demo_v1";
  const copy = o => JSON.parse(JSON.stringify(o));
  const uid = p => p + Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
  let db;
  try { db = JSON.parse(localStorage.getItem(KEY)); } catch (e) {}
  db = db || copy(SEED);
  const save = () => { try { localStorage.setItem(KEY, JSON.stringify(db)); } catch (e) {} };
  const wait = ms => new Promise(r => setTimeout(r, ms));

  async function http(path, options = {}) {
    const res = await fetch(CONFIG.BASE_URL + path, options);
    if (!res.ok) throw new Error("Server returned " + res.status);
    return res.json();
  }
  const json = (method, body) => ({
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });

  function normalizeInvoice(inv) {
    const pi = inv.payment_information || {};
    const paymentStr = typeof pi === "string"
      ? pi
      : [pi.method, pi.status, pi.reference].filter(Boolean).join(" • ") || "—";
    return {
      id: String(inv.id),
      source_filename: inv.source_filename || "",
      currency: inv.currency || "PKR",
      invoice_number: inv.invoice_number || "—",
      invoice_date: inv.invoice_date || "",
      supplier_name: inv.supplier_name || "Unknown Supplier",
      total_amount: inv.total_amount ?? 0,
      tax_amount: inv.tax_amount ?? 0,
      payment_info: paymentStr,
      needs_review: Boolean(inv.needs_review),
      warnings: inv.warnings || [],
      confidence: inv.confidence || null,
    };
  }

  function normalizeTransaction(tx) {
    const signedAmount = tx.type === "debit" ? -Math.abs(tx.amount) : Math.abs(tx.amount);
    return {
      id: tx.transaction_id || String(tx.id),
      date: tx.transaction_date,
      description: tx.description,
      amount: signedAmount,
      category: tx.category || "Other expenses",
    };
  }

  async function tryLive(fn, fallback) {
    if (CONFIG.USE_MOCK) return fallback();
    try {
      return await fn();
    } catch (err) {
      console.warn("[LedgerMind] Backend unreachable, using demo data:", err.message);
      return fallback();
    }
  }

  return {
    async getAll() {
      return tryLive(
        async () => {
          const [rawInvoices, rawTxns, rawReconciliation] = await Promise.all([
            http("/invoices"),
            http("/transactions"),
            http("/reconcile", { method: "POST" }).catch(() => []),
          ]);
          return {
            invoices: rawInvoices.map(normalizeInvoice),
            transactions: rawTxns.map(normalizeTransaction),
            reconciliation: Array.isArray(rawReconciliation) ? rawReconciliation : null,
            reviewed: db.reviewed || [],
            decisions: db.decisions || {},
          };
        },
        () => ({ ...copy(db), reconciliation: null })
      );
    },

    async extractInvoice(file) {
      return tryLive(
        async () => {
          const form = new FormData();
          form.append("file", file);
          const inv = await http("/invoices/upload", { method: "POST", body: form });
          return normalizeInvoice(inv);
        },
        async () => {
          await wait(1200);
          return {
            invoice_number: "INV-" + (1047 + db.invoices.length - SEED.invoices.length),
            invoice_date: "2026-12-22",
            supplier_name: "Sample Supplier",
            total_amount: 15600,
            tax_amount: 2380,
            payment_info: "Bank transfer",
          };
        }
      );
    },

    async saveInvoice(inv) {
      return tryLive(
        async () => {
          if (inv.id && /^\d+$/.test(String(inv.id))) {
            await http("/invoices/" + inv.id, json("PUT", {
              invoice_number: inv.invoice_number,
              invoice_date: inv.invoice_date,
              supplier_name: inv.supplier_name,
              total_amount: Number(inv.total_amount),
              tax_amount: Number(inv.tax_amount),
              needs_review: false,
            }));
          }
          db.invoices.push({ id: inv.id || uid("i"), ...inv });
          save();
        },
        () => {
          db.invoices.push({ id: uid("i"), ...inv });
          save();
        }
      );
    },

    async deleteInvoice(id) {
      return tryLive(
        async () => {
          if (id && /^\d+$/.test(String(id))) {
            await http("/invoices/" + id, { method: "DELETE" });
          }
          db.invoices = db.invoices.filter(i => String(i.id) !== String(id));
          save();
        },
        () => {
          db.invoices = db.invoices.filter(i => String(i.id) !== String(id));
          save();
        }
      );
    },

    async uploadTransactionsCSV(file) {
      return tryLive(
        async () => {
          const form = new FormData();
          form.append("file", file);
          return http("/transactions/upload", { method: "POST", body: form });
        },
        () => {
          throw new Error("Backend unreachable");
        }
      );
    },

    async addTransactions(rows) {
      const csvCell = v => `"${String(v ?? "").replace(/"/g, '""')}"`;
      const csvLines = ["transaction_id,transaction_date,description,amount,type"];
      rows.forEach(r => {
        const rawAmt = Number(r.amount);
        const txType = r.type ? String(r.type).toLowerCase() : (rawAmt < 0 ? "debit" : "credit");
        const txId = r.transaction_id || uid("TXN-").toUpperCase();
        const txDate = r.transaction_date || r.date;
        csvLines.push(
          [txId, txDate, r.description, Math.abs(rawAmt).toFixed(2), txType].map(csvCell).join(",")
        );
      });
      const blob = new Blob([csvLines.join("\n")], { type: "text/csv" });
      const file = new File([blob], "manual_transactions.csv", { type: "text/csv" });

      return tryLive(
        async () => {
          const form = new FormData();
          form.append("file", file);
          return http("/transactions/upload", { method: "POST", body: form });
        },
        () => {
          rows.forEach(r => db.transactions.push({ id: uid("t"), ...r }));
          save();
          return { inserted: rows.length, skipped: 0 };
        }
      );
    },

    async setCategory(id, category) {
      return tryLive(
        async () => {
          await http("/transactions/" + encodeURIComponent(id) + "/category", json("PATCH", { category }));
          const target = db.transactions.find(t => t.id === id);
          if (target) {
            target.category = category;
            save();
          }
        },
        () => {
          const target = db.transactions.find(t => t.id === id);
          if (target) {
            target.category = category;
            save();
          }
        }
      );
    },

    async decide(invoiceId, decision) {
      db.decisions[invoiceId] = decision;
      save();
    },

    async reviewAlert(id) {
      if (!db.reviewed.includes(id)) {
        db.reviewed.push(id);
        save();
      }
    },

    reset() {
      db = copy(SEED);
      save();
    },
  };
})();
