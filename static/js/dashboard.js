import { api } from "/js/api.js";

const currentUserEl = document.getElementById("current-user");
const logoutBtn = document.getElementById("logout-btn");
const newDocBtn = document.getElementById("new-doc-btn");
const importFileInput = document.getElementById("import-file");
const importBtn = document.getElementById("import-btn");
const ownedContainer = document.getElementById("owned-container");
const sharedContainer = document.getElementById("shared-container");
const errorEl = document.getElementById("dashboard-error");

const ALLOWED_EXTENSIONS = new Set([".txt", ".md", ".docx"]);
const MAX_IMPORT_BYTES = 2 * 1024 * 1024;

function showError(message) {
  errorEl.textContent = message;
  errorEl.classList.remove("hidden");
}

function clearError() {
  errorEl.textContent = "";
  errorEl.classList.add("hidden");
}

function getExtension(filename) {
  const idx = filename.lastIndexOf(".");
  return idx === -1 ? "" : filename.slice(idx).toLowerCase();
}

function formatDate(isoString) {
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) {
    return "";
  }
  return date.toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function renderDocumentList(container, docs, options = {}) {
  const { showOwner = false, emptyText = "No documents yet." } = options;
  container.replaceChildren();

  if (!docs || docs.length === 0) {
    const empty = document.createElement("div");
    empty.className = "empty-state";
    empty.textContent = emptyText;
    container.appendChild(empty);
    return;
  }

  const list = document.createElement("ul");
  list.className = "doc-list";

  for (const doc of docs) {
    const item = document.createElement("li");
    item.className = "doc-item";

    const link = document.createElement("a");
    link.className = "doc-link";
    link.href = `/editor.html?id=${encodeURIComponent(doc.id)}`;

    const titleSpan = document.createElement("span");
    titleSpan.className = "doc-title";
    titleSpan.textContent = doc.title;

    const metaSpan = document.createElement("span");
    metaSpan.className = "doc-meta";
    const formatted = formatDate(doc.updated_at);
    metaSpan.textContent = showOwner
      ? `Owner: ${doc.owner_name} · ${formatted}`
      : formatted;

    link.append(titleSpan, metaSpan);
    item.appendChild(link);
    list.appendChild(item);
  }

  container.appendChild(list);
}

async function init() {
  clearError();
  try {
    const me = await api("/api/me");
    currentUserEl.textContent = me.name;

    const data = await api("/api/documents");
    renderDocumentList(ownedContainer, data.owned, {
      showOwner: false,
      emptyText: "You have not created any documents yet.",
    });
    renderDocumentList(sharedContainer, data.shared, {
      showOwner: true,
      emptyText: "No documents have been shared with you yet.",
    });
  } catch (err) {
    if (err.status !== 401) {
      showError(err.message);
    }
  }
}

newDocBtn.addEventListener("click", async () => {
  clearError();
  newDocBtn.disabled = true;
  try {
    const doc = await api("/api/documents", { method: "POST" });
    window.location.href = `/editor.html?id=${encodeURIComponent(doc.id)}`;
  } catch (err) {
    if (err.status !== 401) {
      showError(err.message);
    }
    newDocBtn.disabled = false;
  }
});

importBtn.addEventListener("click", () => {
  clearError();
  importFileInput.click();
});

importFileInput.addEventListener("change", async () => {
  clearError();
  const file = importFileInput.files && importFileInput.files[0];
  if (!file) {
    return;
  }

  const ext = getExtension(file.name);
  if (!ALLOWED_EXTENSIONS.has(ext)) {
    importFileInput.value = "";
    showError("Unsupported file type. Choose a .txt, .md, or .docx file.");
    return;
  }

  if (file.size > MAX_IMPORT_BYTES) {
    importFileInput.value = "";
    showError("File is too large. Maximum size is 2 MB.");
    return;
  }

  const formData = new FormData();
  formData.append("file", file);

  importBtn.disabled = true;
  importBtn.textContent = "Uploading…";
  try {
    const doc = await api("/api/documents/import", {
      method: "POST",
      body: formData,
    });
    window.location.href = `/editor.html?id=${encodeURIComponent(doc.id)}`;
  } catch (err) {
    if (err.status !== 401) {
      showError(err.message);
    }
    importBtn.disabled = false;
    importBtn.textContent = "Upload file";
    importFileInput.value = "";
  }
});

logoutBtn.addEventListener("click", async () => {
  try {
    await api("/api/logout", { method: "POST", redirectOnUnauthorized: false });
  } finally {
    window.location.href = "/index.html";
  }
});

init();
