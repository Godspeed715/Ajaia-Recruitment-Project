import { Editor } from "https://esm.sh/@tiptap/core@3.35.3";
import StarterKit from "https://esm.sh/@tiptap/starter-kit@3.35.3";

import { api } from "/js/api.js";

const titleInput = document.getElementById("doc-title");
const saveStatusEl = document.getElementById("save-status");
const saveBtn = document.getElementById("save-btn");
const historyBtn = document.getElementById("history-btn");
const historyDialog = document.getElementById("history-dialog");
const historyListEl = document.getElementById("history-list");
const historyErrorEl = document.getElementById("history-error");
const historyCloseBtn = document.getElementById("history-close-btn");
const exportMdBtn = document.getElementById("export-md-btn");
const exportPdfBtn = document.getElementById("export-pdf-btn");
const shareBtn = document.getElementById("share-btn");
const shareDialog = document.getElementById("share-dialog");
const shareForm = document.getElementById("share-form");
const shareUserSelect = document.getElementById("share-user-select");
const shareRoleSelect = document.getElementById("share-role-select");
const shareSubmitBtn = document.getElementById("share-submit-btn");
const shareListEl = document.getElementById("share-list");
const shareErrorEl = document.getElementById("share-error");
const shareCloseBtn = document.getElementById("share-close-btn");
const logoutBtn = document.getElementById("logout-btn");
const bannerEl = document.getElementById("editor-banner");
const bannerTextEl = document.getElementById("editor-banner-text");
const retrySaveBtn = document.getElementById("retry-save-btn");
const editorEl = document.getElementById("editor");
const toolbarEl = document.querySelector(".toolbar");
const toolbarButtons = document.querySelectorAll(".toolbar button[data-action]");

const params = new URLSearchParams(window.location.search);
const docId = params.get("id");

if (!docId) {
  window.location.href = "/dashboard.html";
}

let editor = null;
let isReadOnly = false;
let version = 1;
let lastSavedTitle = "";
let lastSavedContent = "";
let dirty = false;
let inFlight = false;
let pendingAfterFlight = false;
let conflictLocked = false;
let authPaused = false;
let initializing = true;

function setStatus(text, tone = "") {
  saveStatusEl.textContent = text;
  saveStatusEl.className = "save-status";
  if (tone) {
    saveStatusEl.classList.add(tone);
  }
}

function updateSaveButton() {
  if (isReadOnly) {
    saveBtn.classList.add("hidden");
    return;
  }
  saveBtn.disabled = inFlight || conflictLocked || !dirty;
}

function showBanner(message, { isError = false, showRetry = false } = {}) {
  bannerTextEl.textContent = message;
  bannerEl.className = `banner ${isError ? "error" : "warning"}`;
  retrySaveBtn.classList.toggle("hidden", !showRetry);
}

function hideBanner() {
  bannerTextEl.textContent = "";
  bannerEl.classList.add("hidden");
  retrySaveBtn.classList.add("hidden");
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

function markDirty() {
  if (initializing || conflictLocked || isReadOnly) {
    return;
  }
  dirty = true;
  if (inFlight) {
    pendingAfterFlight = true;
  }
  setStatus("Unsaved");
  updateSaveButton();
}

async function flushSave() {
  if (!editor || conflictLocked || isReadOnly) {
    return;
  }
  if (inFlight) {
    if (dirty) {
      pendingAfterFlight = true;
    }
    return;
  }

  const trimmedTitle = titleInput.value.trim();
  const currentContent = editor.getHTML();

  const titleChanged = trimmedTitle !== lastSavedTitle;
  const contentChanged = currentContent !== lastSavedContent;

  if (!titleChanged && !contentChanged) {
    dirty = false;
    setStatus("Saved", "saved");
    updateSaveButton();
    return;
  }

  if (!trimmedTitle) {
    setStatus("Not saved", "error");
    showBanner("Title cannot be empty. Enter a title (1–200 characters) to save.", {
      isError: true,
    });
    return;
  }

  const payload = { version };
  if (titleChanged) {
    payload.title = trimmedTitle;
  }
  if (contentChanged) {
    payload.content_html = currentContent;
  }

  inFlight = true;
  pendingAfterFlight = false;
  setStatus("Saving");
  updateSaveButton();

  try {
    const updated = await api(`/api/documents/${encodeURIComponent(docId)}`, {
      method: "PATCH",
      body: payload,
      redirectOnUnauthorized: false,
    });

    version = updated.version;
    if (titleChanged) {
      lastSavedTitle = updated.title;
      document.title = `${updated.title} — Docs Editor`;
    }
    if (contentChanged) {
      lastSavedContent = currentContent;
    }
    authPaused = false;
    hideBanner();

    const stillChanged =
      titleInput.value.trim() !== lastSavedTitle ||
      editor.getHTML() !== lastSavedContent;

    if (pendingAfterFlight || stillChanged) {
      dirty = true;
      setStatus("Unsaved");
    } else {
      dirty = false;
      setStatus("Saved", "saved");
    }
  } catch (err) {
    if (err.status === 409) {
      conflictLocked = true;
      setStatus("Not saved", "error");
      showBanner(
        "This document was updated elsewhere. Saving is paused—copy your text and reload this page.",
        { isError: true }
      );
    } else if (err.status === 401) {
      authPaused = true;
      setStatus("Not saved", "error");
      showBanner(
        "Your session expired. Your text is still here—log in again in another tab, then click Retry save.",
        { isError: false, showRetry: true }
      );
    } else {
      setStatus("Not saved", "error");
      showBanner(err.message, { isError: true, showRetry: true });
    }
  } finally {
    inFlight = false;
    updateSaveButton();
  }
}

function updateToolbarState() {
  if (!editor) {
    return;
  }
  const activeMap = {
    bold: editor.isActive("bold"),
    italic: editor.isActive("italic"),
    underline: editor.isActive("underline"),
    paragraph: editor.isActive("paragraph"),
    h1: editor.isActive("heading", { level: 1 }),
    h2: editor.isActive("heading", { level: 2 }),
    h3: editor.isActive("heading", { level: 3 }),
    bulletList: editor.isActive("bulletList"),
    orderedList: editor.isActive("orderedList"),
  };
  for (const btn of toolbarButtons) {
    const action = btn.dataset.action;
    btn.classList.toggle("active", Boolean(activeMap[action]));
  }
}

function bindToolbar() {
  for (const btn of toolbarButtons) {
    btn.addEventListener("click", () => {
      if (!editor) {
        return;
      }
      const action = btn.dataset.action;
      const chain = editor.chain().focus();
      switch (action) {
        case "bold":
          chain.toggleBold().run();
          break;
        case "italic":
          chain.toggleItalic().run();
          break;
        case "underline":
          chain.toggleUnderline().run();
          break;
        case "paragraph":
          chain.setParagraph().run();
          break;
        case "h1":
          chain.toggleHeading({ level: 1 }).run();
          break;
        case "h2":
          chain.toggleHeading({ level: 2 }).run();
          break;
        case "h3":
          chain.toggleHeading({ level: 3 }).run();
          break;
        case "bulletList":
          chain.toggleBulletList().run();
          break;
        case "orderedList":
          chain.toggleOrderedList().run();
          break;
      }
      updateToolbarState();
    });
  }
}

async function init() {
  try {
    const doc = await api(`/api/documents/${encodeURIComponent(docId)}`);
    version = doc.version;
    lastSavedTitle = doc.title;
    titleInput.value = doc.title;
    document.title = `${doc.title} — Docs Editor`;

    if (doc.role === "owner") {
      shareBtn.classList.remove("hidden");
    }

    isReadOnly = doc.role === "viewer";
    if (isReadOnly) {
      titleInput.disabled = true;
      toolbarEl.classList.add("hidden");
      saveBtn.classList.add("hidden");
    }

    editor = new Editor({
      element: editorEl,
      editable: !isReadOnly,
      extensions: [
        StarterKit.configure({
          heading: { levels: [1, 2, 3] },
          link: false,
          blockquote: false,
          code: false,
          codeBlock: false,
          horizontalRule: false,
          strike: false,
        }),
      ],
      content: doc.content_html,
      onUpdate: () => {
        markDirty();
      },
      onSelectionUpdate: () => {
        updateToolbarState();
      },
      onTransaction: () => {
        updateToolbarState();
      },
    });

    lastSavedContent = editor.getHTML();
    initializing = false;
    setStatus(isReadOnly ? "View only" : "Saved", isReadOnly ? "" : "saved");
    updateSaveButton();
    if (!isReadOnly) {
      bindToolbar();
      updateToolbarState();
    }
  } catch (err) {
    if (err.status !== 401) {
      showBanner(err.message, { isError: true });
      setStatus("Not saved", "error");
    }
  }
}

titleInput.addEventListener("input", () => {
  markDirty();
});

saveBtn.addEventListener("click", () => {
  flushSave();
});

retrySaveBtn.addEventListener("click", () => {
  authPaused = false;
  flushSave();
});

window.addEventListener("keydown", (event) => {
  if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "s") {
    event.preventDefault();
    if (!isReadOnly && dirty) {
      flushSave();
    }
  }
});

/* Export */
exportMdBtn.addEventListener("click", () => {
  window.location.href = `/api/documents/${encodeURIComponent(docId)}/export?format=md`;
});

exportPdfBtn.addEventListener("click", () => {
  window.print();
});

/* Version history */
function showHistoryError(message) {
  historyErrorEl.textContent = message;
  historyErrorEl.classList.remove("hidden");
}

function clearHistoryError() {
  historyErrorEl.textContent = "";
  historyErrorEl.classList.add("hidden");
}

function renderHistory(versions) {
  historyListEl.replaceChildren();
  if (!versions || versions.length === 0) {
    const li = document.createElement("li");
    li.className = "share-item";
    li.textContent = "No saved versions yet.";
    historyListEl.appendChild(li);
    return;
  }

  for (const item of versions) {
    const li = document.createElement("li");
    li.className = "share-item";

    const meta = document.createElement("div");
    meta.className = "history-meta";

    const title = document.createElement("span");
    title.className = "history-title";
    title.textContent = `v${item.version} — ${item.title}`;

    const sub = document.createElement("span");
    sub.className = "history-sub";
    sub.textContent = `Saved by ${item.saved_by_name} · ${formatDate(item.created_at)}`;

    meta.append(title, sub);
    li.appendChild(meta);

    if (item.version === version) {
      const badge = document.createElement("span");
      badge.className = "role-badge";
      badge.textContent = "Current";
      li.appendChild(badge);
    } else if (!isReadOnly) {
      const restoreBtn = document.createElement("button");
      restoreBtn.type = "button";
      restoreBtn.textContent = "Restore";
      restoreBtn.addEventListener("click", () => restoreVersion(item.version, restoreBtn));
      li.appendChild(restoreBtn);
    }

    historyListEl.appendChild(li);
  }
}

async function restoreVersion(targetVersion, btn) {
  clearHistoryError();
  btn.disabled = true;
  try {
    const restored = await api(
      `/api/documents/${encodeURIComponent(docId)}/versions/${targetVersion}/restore`,
      { method: "POST" }
    );
    initializing = true;
    version = restored.version;
    lastSavedTitle = restored.title;
    titleInput.value = restored.title;
    document.title = `${restored.title} — Docs Editor`;
    editor.commands.setContent(restored.content_html, { emitUpdate: false });
    lastSavedContent = editor.getHTML();
    initializing = false;
    dirty = false;
    conflictLocked = false;
    authPaused = false;
    hideBanner();
    setStatus("Saved", "saved");
    updateSaveButton();
    historyDialog.close();
  } catch (err) {
    if (err.status !== 401) {
      showHistoryError(err.message);
    }
    btn.disabled = false;
  }
}

historyBtn.addEventListener("click", async () => {
  clearHistoryError();
  try {
    const versions = await api(`/api/documents/${encodeURIComponent(docId)}/versions`);
    renderHistory(versions);
    historyDialog.showModal();
  } catch (err) {
    if (err.status !== 401) {
      showBanner(err.message, { isError: true });
    }
  }
});

historyCloseBtn.addEventListener("click", () => {
  historyDialog.close();
});

/* Share dialog */
function showShareError(message) {
  shareErrorEl.textContent = message;
  shareErrorEl.classList.remove("hidden");
}

function clearShareError() {
  shareErrorEl.textContent = "";
  shareErrorEl.classList.add("hidden");
}

function renderShareDialog(demoUsers, accessList) {
  const accessIds = new Set(accessList.map((u) => u.id));
  const candidates = demoUsers.filter((u) => !accessIds.has(u.id));

  shareUserSelect.replaceChildren();
  if (candidates.length === 0) {
    const opt = document.createElement("option");
    opt.value = "";
    opt.textContent = "All users have access";
    shareUserSelect.appendChild(opt);
    shareUserSelect.disabled = true;
    shareRoleSelect.disabled = true;
    shareSubmitBtn.disabled = true;
  } else {
    for (const user of candidates) {
      const opt = document.createElement("option");
      opt.value = String(user.id);
      opt.textContent = user.name;
      shareUserSelect.appendChild(opt);
    }
    shareUserSelect.disabled = false;
    shareRoleSelect.disabled = false;
    shareSubmitBtn.disabled = false;
  }

  shareListEl.replaceChildren();
  for (const member of accessList) {
    const li = document.createElement("li");
    li.className = "share-item";

    const nameSpan = document.createElement("span");
    nameSpan.textContent = member.name;

    li.appendChild(nameSpan);

    if (member.role === "owner") {
      const roleSpan = document.createElement("span");
      roleSpan.className = "role-badge";
      roleSpan.textContent = "owner";
      li.appendChild(roleSpan);
    } else {
      const roleSelect = document.createElement("select");
      roleSelect.setAttribute("aria-label", `Role for ${member.name}`);
      for (const value of ["editor", "viewer"]) {
        const opt = document.createElement("option");
        opt.value = value;
        opt.textContent = value === "editor" ? "Editor" : "Viewer";
        opt.selected = member.role === value;
        roleSelect.appendChild(opt);
      }
      roleSelect.addEventListener("change", async () => {
        clearShareError();
        roleSelect.disabled = true;
        try {
          const updatedAccess = await api(
            `/api/documents/${encodeURIComponent(docId)}/shares`,
            {
              method: "POST",
              body: { user_id: member.id, role: roleSelect.value },
            }
          );
          renderShareDialog(demoUsers, updatedAccess);
        } catch (err) {
          if (err.status !== 401) {
            showShareError(err.message);
          }
          roleSelect.value = member.role;
          roleSelect.disabled = false;
        }
      });

      const removeBtn = document.createElement("button");
      removeBtn.type = "button";
      removeBtn.className = "share-remove-btn";
      removeBtn.textContent = "Remove";
      removeBtn.setAttribute("aria-label", `Remove access for ${member.name}`);
      removeBtn.addEventListener("click", async () => {
        clearShareError();
        removeBtn.disabled = true;
        roleSelect.disabled = true;
        try {
          const updatedAccess = await api(
            `/api/documents/${encodeURIComponent(docId)}/shares/${member.id}`,
            { method: "DELETE" }
          );
          renderShareDialog(demoUsers, updatedAccess);
        } catch (err) {
          if (err.status !== 401) {
            showShareError(err.message);
          }
          removeBtn.disabled = false;
          roleSelect.disabled = false;
        }
      });

      const controls = document.createElement("div");
      controls.className = "share-item-controls";
      controls.append(roleSelect, removeBtn);
      li.appendChild(controls);
    }

    shareListEl.appendChild(li);
  }
}

shareBtn.addEventListener("click", async () => {
  clearShareError();
  try {
    const [demoUsers, accessList] = await Promise.all([
      api("/api/demo-users"),
      api(`/api/documents/${encodeURIComponent(docId)}/shares`),
    ]);
    renderShareDialog(demoUsers, accessList);
    shareDialog.showModal();
  } catch (err) {
    if (err.status !== 401) {
      showBanner(err.message, { isError: true });
    }
  }
});

shareForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  clearShareError();
  const userId = Number(shareUserSelect.value);
  if (!userId) {
    return;
  }
  shareSubmitBtn.disabled = true;
  try {
    const [demoUsers, accessList] = await Promise.all([
      api("/api/demo-users"),
      api(`/api/documents/${encodeURIComponent(docId)}/shares`, {
        method: "POST",
        body: { user_id: userId, role: shareRoleSelect.value },
      }),
    ]);
    renderShareDialog(demoUsers, accessList);
  } catch (err) {
    if (err.status !== 401) {
      showShareError(err.message);
    }
    shareSubmitBtn.disabled = false;
  }
});

shareCloseBtn.addEventListener("click", () => {
  shareDialog.close();
});

logoutBtn.addEventListener("click", async () => {
  try {
    await api("/api/logout", { method: "POST", redirectOnUnauthorized: false });
  } finally {
    window.location.href = "/index.html";
  }
});

window.addEventListener("beforeunload", (event) => {
  if (dirty || inFlight || authPaused || conflictLocked) {
    event.preventDefault();
    event.returnValue = "";
  }
});

init();
