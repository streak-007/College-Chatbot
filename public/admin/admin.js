/* JCET Hubballi FAQ Admin Console — ES module, memory-only token, textContent only */

let authToken = null;
let editingSlug = null;

const el = (id) => document.getElementById(id);

function showBanner(message) {
  const banner = el("status-banner");
  banner.textContent = message;
  banner.classList.remove("hidden");
}

function clearBanner() {
  const banner = el("status-banner");
  banner.textContent = "";
  banner.classList.add("hidden");
}

async function apiFetch(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  if (authToken) {
    headers.Authorization = `Bearer ${authToken}`;
  }
  if (options.body && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }
  const resp = await fetch(path, { ...options, headers });
  const data = await resp.json().catch(() => ({}));
  if (!resp.ok) {
    const msg = data?.error?.message || `Request failed (${resp.status})`;
    throw new Error(msg);
  }
  return data;
}

function splitCsv(raw) {
  return raw
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);
}

function resetFaqForm() {
  editingSlug = null;
  el("editor-heading").textContent = "Create New FAQ";
  el("f-slug").value = "";
  el("f-slug").disabled = false;
  el("f-category").value = "about";
  el("f-status").value = "draft";
  el("f-last-verified").value = "";
  el("f-source-type").value = "official_website";
  el("f-source-url").value = "";
  el("f-question").value = "";
  el("f-aliases").value = "";
  el("f-keywords").value = "";
  el("f-facts").value = "";
  el("f-answer").value = "";
  el("archive-faq-btn").classList.add("hidden");
}

function populateFaqForm(faq) {
  editingSlug = faq.slug;
  el("editor-heading").textContent = `Edit FAQ: ${faq.slug}`;
  el("f-slug").value = faq.slug || "";
  el("f-slug").disabled = true;
  el("f-category").value = faq.category || "about";
  el("f-status").value = faq.status || "draft";
  el("f-last-verified").value = faq.last_verified || "";
  el("f-source-type").value = faq.source_type || "none";
  el("f-source-url").value = faq.source_url || "";
  el("f-question").value = faq.question || "";
  el("f-aliases").value = (faq.aliases || []).join(", ");
  el("f-keywords").value = (faq.keywords || []).join(", ");
  el("f-facts").value = (faq.facts || []).join(", ");
  el("f-answer").value = faq.answer || "";
  el("archive-faq-btn").classList.remove("hidden");
}

function renderFaqTable(faqs) {
  const tbody = el("faq-tbody");
  tbody.textContent = "";
  for (const faq of faqs) {
    const tr = document.createElement("tr");
    const tdSlug = document.createElement("td");
    tdSlug.textContent = faq.slug;
    const tdCat = document.createElement("td");
    tdCat.textContent = faq.category;
    const tdStatus = document.createElement("td");
    tdStatus.textContent = faq.status;
    const tdQ = document.createElement("td");
    tdQ.textContent = faq.question;
    const tdAct = document.createElement("td");
    const editBtn = document.createElement("button");
    editBtn.type = "button";
    editBtn.className = "btn btn-secondary";
    editBtn.dataset.slug = faq.slug;
    editBtn.textContent = "Edit";
    editBtn.addEventListener("click", () => populateFaqForm(faq));
    tdAct.appendChild(editBtn);
    tr.append(tdSlug, tdCat, tdStatus, tdQ, tdAct);
    tbody.appendChild(tr);
  }
}

function renderUnanswered(items) {
  const ul = el("unanswered-list");
  ul.textContent = "";
  for (const item of items) {
    const li = document.createElement("li");
    const span = document.createElement("span");
    span.textContent = `${item.question_redacted} (asked ${item.times_asked}x)`;
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "btn btn-secondary";
    btn.textContent = "Create FAQ from this";
    btn.addEventListener("click", () => {
      resetFaqForm();
      el("f-question").value = item.question_redacted || "";
      el("f-question").focus();
    });
    li.append(span, btn);
    ul.appendChild(li);
  }
}

function renderFeedback(items) {
  const ul = el("feedback-list");
  ul.textContent = "";
  for (const item of items) {
    const li = document.createElement("li");
    const ratingText = item.rating > 0 ? "Helpful (+1)" : "Not helpful (-1)";
    const comment = item.comment_redacted ? ` — ${item.comment_redacted}` : "";
    li.textContent = `${ratingText}${comment}`;
    ul.appendChild(li);
  }
}

async function loadDashboardData() {
  const q = encodeURIComponent(el("faq-search").value.trim());
  const st = encodeURIComponent(el("faq-status-filter").value);
  const [faqData, unData, fbData] = await Promise.all([
    apiFetch(`/api/admin/faqs?q=${q}&status=${st}`),
    apiFetch("/api/admin/unanswered"),
    apiFetch("/api/admin/feedback"),
  ]);
  renderFaqTable(faqData.faqs || []);
  renderUnanswered(unData.items || []);
  renderFeedback(fbData.items || []);
}

el("login-form").addEventListener("submit", async (evt) => {
  evt.preventDefault();
  clearBanner();
  try {
    const res = await apiFetch("/api/admin/login", {
      method: "POST",
      body: JSON.stringify({
        email: el("login-email").value.trim(),
        password: el("login-password").value,
      }),
    });
    authToken = res.access_token;
    el("login-password").value = "";
    el("admin-user-label").textContent = res.email || "admin";
    el("login-section").classList.add("hidden");
    el("dashboard-section").classList.remove("hidden");
    el("signout-btn").classList.remove("hidden");
    resetFaqForm();
    await loadDashboardData();
  } catch (err) {
    showBanner(err.message);
  }
});

el("signout-btn").addEventListener("click", () => {
  authToken = null;
  editingSlug = null;
  el("admin-user-label").textContent = "";
  el("dashboard-section").classList.add("hidden");
  el("signout-btn").classList.add("hidden");
  el("login-section").classList.remove("hidden");
  clearBanner();
});

el("faq-search").addEventListener("input", () => {
  loadDashboardData().catch((e) => showBanner(e.message));
});
el("faq-status-filter").addEventListener("change", () => {
  loadDashboardData().catch((e) => showBanner(e.message));
});
el("new-faq-btn").addEventListener("click", resetFaqForm);
el("reset-form-btn").addEventListener("click", resetFaqForm);

el("faq-form").addEventListener("submit", async (evt) => {
  evt.preventDefault();
  clearBanner();
  const payload = {
    slug: el("f-slug").value.trim(),
    category: el("f-category").value,
    question: el("f-question").value.trim(),
    aliases: splitCsv(el("f-aliases").value),
    keywords: splitCsv(el("f-keywords").value),
    answer: el("f-answer").value.trim(),
    facts: splitCsv(el("f-facts").value),
    source_type: el("f-source-type").value,
    source_url: el("f-source-url").value.trim() || null,
    status: el("f-status").value,
    last_verified: el("f-last-verified").value.trim() || null,
  };
  try {
    if (editingSlug) {
      await apiFetch(`/api/admin/faqs/${encodeURIComponent(editingSlug)}`, {
        method: "PUT",
        body: JSON.stringify(payload),
      });
      showBanner(`Updated FAQ ${editingSlug}.`);
    } else {
      await apiFetch("/api/admin/faqs", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      showBanner(`Created FAQ ${payload.slug}.`);
    }
    resetFaqForm();
    await loadDashboardData();
  } catch (err) {
    showBanner(err.message);
  }
});

el("archive-faq-btn").addEventListener("click", async () => {
  if (!editingSlug) return;
  clearBanner();
  try {
    await apiFetch(`/api/admin/faqs/${encodeURIComponent(editingSlug)}`, { method: "DELETE" });
    showBanner(`Archived FAQ ${editingSlug}.`);
    resetFaqForm();
    await loadDashboardData();
  } catch (err) {
    showBanner(err.message);
  }
});

el("preview-form").addEventListener("submit", async (evt) => {
  evt.preventDefault();
  clearBanner();
  const q = el("preview-q").value.trim();
  if (!q) return;
  try {
    const res = await apiFetch(`/api/admin/preview?q=${encodeURIComponent(q)}`);
    el("preview-output").textContent =
      `Route: ${res.route} (score: ${res.confidence})\nAnswer: ${res.answer}`;
  } catch (err) {
    showBanner(err.message);
  }
});

el("reindex-btn").addEventListener("click", async () => {
  clearBanner();
  try {
    const res = await apiFetch("/api/admin/reindex", { method: "POST" });
    showBanner(`Reindexed ${res.updated} FAQs.`);
  } catch (err) {
    showBanner(err.message);
  }
});

el("export-btn").addEventListener("click", async () => {
  clearBanner();
  try {
    const res = await apiFetch("/api/admin/export");
    const blob = new Blob([JSON.stringify(res.faqs, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "jcet-faqs-export.json";
    a.click();
    URL.revokeObjectURL(url);
  } catch (err) {
    showBanner(err.message);
  }
});
