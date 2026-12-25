import { api } from "/js/api.js";

const userButtonsEl = document.getElementById("user-buttons");
const errorEl = document.getElementById("login-error");

function showError(message) {
  errorEl.textContent = message;
  errorEl.classList.remove("hidden");
}

function clearError() {
  errorEl.textContent = "";
  errorEl.classList.add("hidden");
}

async function loadDemoUsers() {
  clearError();
  try {
    const users = await api("/api/demo-users", { redirectOnUnauthorized: false });
    userButtonsEl.replaceChildren();
    for (const user of users) {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "user-btn";

      const nameSpan = document.createElement("span");
      nameSpan.textContent = user.name;

      const actionSpan = document.createElement("span");
      actionSpan.className = "muted";
      actionSpan.textContent = "Sign in";

      button.append(nameSpan, actionSpan);
      button.addEventListener("click", () => signIn(user.id, button));
      userButtonsEl.appendChild(button);
    }
  } catch (err) {
    showError(err.message);
  }
}

async function signIn(userId, button) {
  clearError();
  const allButtons = userButtonsEl.querySelectorAll("button");
  for (const btn of allButtons) {
    btn.disabled = true;
  }
  try {
    await api("/api/login", {
      method: "POST",
      body: { user_id: userId },
      redirectOnUnauthorized: false,
    });
    window.location.href = "/dashboard.html";
  } catch (err) {
    showError(err.message);
    for (const btn of allButtons) {
      btn.disabled = false;
    }
    button.focus();
  }
}

loadDemoUsers();
