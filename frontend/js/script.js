/**
 * ServiceConnect - Core Frontend Client
 * Handles API communication, authentication state, role-based page protection,
 * toasts, and UI utilities.
 */

const API_BASE = window.location.origin.includes(":8000") 
  ? "/api" 
  : "http://127.0.0.1:8000/api";

// ================= Authentication Storage =================
function getToken() {
  return localStorage.getItem("sc_token");
}

function getUser() {
  const u = localStorage.getItem("sc_user");
  return u ? JSON.parse(u) : null;
}

function getRole() {
  return localStorage.getItem("sc_role");
}

function setAuth(token, role, user) {
  localStorage.setItem("sc_token", token);
  localStorage.setItem("sc_role", role);
  localStorage.setItem("sc_user", JSON.stringify(user));
}

function logout() {
  localStorage.removeItem("sc_token");
  localStorage.removeItem("sc_role");
  localStorage.removeItem("sc_user");
  showToast("Logged out successfully.", "info");
  setTimeout(() => {
    window.location.href = "/login.html";
  }, 400);
}

// ================= Route Protection =================
function requireAuth(allowedRole = null) {
  const token = getToken();
  const role = getRole();

  if (!token) {
    window.location.href = `/login.html?redirect=${encodeURIComponent(window.location.pathname)}`;
    return false;
  }

  if (allowedRole && role !== allowedRole) {
    showToast(`Access denied: requires ${allowedRole} account.`, "error");
    if (role === "customer") {
      window.location.href = "/customer.html";
    } else if (role === "provider") {
      window.location.href = "/provider.html";
    } else {
      window.location.href = "/index.html";
    }
    return false;
  }

  return true;
}

// ================= API Fetch Helper =================
async function apiRequest(endpoint, options = {}) {
  const url = `${API_BASE}${endpoint}`;
  const headers = {
    "Content-Type": "application/json",
    ...(options.headers || {})
  };

  const token = getToken();
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  try {
    const response = await fetch(url, {
      ...options,
      headers
    });

    const data = await response.json().catch(() => null);

    if (!response.ok) {
      if (response.status === 401 && !endpoint.includes("/auth/login")) {
        // Token expired or invalid
        localStorage.clear();
        window.location.href = "/login.html?expired=1";
        return;
      }
      const errorMsg = data && (data.detail || data.message) 
        ? (typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail))
        : `Request failed with status ${response.status}`;
      throw new Error(errorMsg);
    }

    return data;
  } catch (err) {
    console.error(`API Error on [${endpoint}]:`, err);
    throw err;
  }
}

// ================= Toast Notifications =================
function showToast(message, type = "info") {
  let container = document.getElementById("toast-container");
  if (!container) {
    container = document.createElement("div");
    container.id = "toast-container";
    container.className = "toast-container";
    document.body.appendChild(container);
  }

  const toast = document.createElement("div");
  toast.className = `toast toast-${type}`;
  toast.innerHTML = `
    <span>${type === "success" ? "✓" : type === "error" ? "⚠" : "ℹ"}</span>
    <span>${message}</span>
  `;
  container.appendChild(toast);

  setTimeout(() => {
    toast.style.opacity = "0";
    toast.style.transform = "translateY(10px)";
    setTimeout(() => toast.remove(), 250);
  }, 4000);
}

// ================= UI Helpers =================
function formatCurrency(amount) {
  if (amount == null) return "₹0";
  return `₹${Number(amount).toLocaleString('en-IN')}`;
}

function formatDate(dateStr) {
  if (!dateStr) return "-";
  const d = new Date(dateStr);
  return d.toLocaleDateString("en-IN", {
    year: "numeric",
    month: "short",
    day: "numeric"
  });
}

function renderStars(rating) {
  const full = Math.floor(rating || 0);
  const half = (rating % 1) >= 0.5 ? 1 : 0;
  const empty = 5 - full - half;
  let html = "";
  for (let i = 0; i < full; i++) html += "★";
  if (half) html += "★";
  for (let i = 0; i < empty; i++) html += "☆";
  return `<span class="star-rating" title="${rating} out of 5 stars">${html}</span>`;
}

function getStatusBadge(status) {
  const s = (status || "").toLowerCase();
  return `<span class="badge badge-${s}">${status || "Unknown"}</span>`;
}

// ================= Dynamic Navbar State =================
function initNavbar() {
  const authNav = document.getElementById("nav-auth-container");
  if (!authNav) return;

  const token = getToken();
  const user = getUser();
  const role = getRole();

  if (token && user) {
    const dashboardUrl = role === "provider" ? "/provider.html" : "/customer.html";
    authNav.innerHTML = `
      <div style="display: flex; align-items: center; gap: 0.75rem;">
        <span style="font-size: 0.9rem; color: var(--text-secondary);">
          Hello, <strong>${user.full_name.split(' ')[0]}</strong> 
          <span style="font-size: 0.75rem; background: var(--bg-subtle); padding: 2px 6px; border-radius: 4px; text-transform: uppercase;">${role}</span>
        </span>
        <a href="${dashboardUrl}" class="btn btn-outline btn-sm">Dashboard</a>
        <button onclick="logout()" class="btn btn-sm btn-outline" style="color: var(--status-cancelled-text) !important;">Logout</button>
      </div>
    `;
  } else {
    authNav.innerHTML = `
      <a href="/login.html" class="btn btn-outline btn-sm">Login</a>
      <a href="/register.html" class="btn btn-primary btn-sm">Register</a>
    `;
  }
}

// Modal handling
function openModal(id) {
  const el = document.getElementById(id);
  if (el) el.classList.add("active");
}

function closeModal(id) {
  const el = document.getElementById(id);
  if (el) el.classList.remove("active");
}

// Auto-run on DOM ready
document.addEventListener("DOMContentLoaded", () => {
  initNavbar();
});
