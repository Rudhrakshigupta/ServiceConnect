/**
 * ServiceConnect - Core Frontend Client
 * Handles API communication, authentication state, role-based page protection,
 * category metadata, toasts, and UI utilities.
 */

const API_BASE = window.location.origin.includes(":8000")
  ? "/api"
  : "http://127.0.0.1:8000/api";

// Shared Main Categories Metadata (Preserved + Upgraded Categories)
const SERVICE_CATEGORIES = [
  { name: "Salon Services", group: "beauty", image: "/static/images/categories/salon.jpg", tag: "Beauty & Grooming", desc: "Haircut, hairstyling, hair spa, hair colouring, facials, waxing, threading, manicure, pedicure & home salon." },
  { name: "Spa Services", group: "beauty", image: "/static/images/categories/spa.jpg", tag: "Wellness & Spa", desc: "Full body massage, head & foot massage, relaxation therapy, body spa & doorstep home spa." },
  { name: "Makeup Artist Services", group: "weddings", image: "/static/images/categories/makeup.jpg", tag: "Bridal & Events", desc: "Bridal makeup, engagement, reception, party, wedding guest, HD & airbrush makeup, hairstyling & draping." },
  { name: "Mehndi Artist Services", group: "weddings", image: "/static/images/categories/mehndi.svg", tag: "Weddings & Festivities", desc: "Bridal mehndi, Arabic, traditional, Rajasthani, engagement, party, hand & feet mehndi designs." },
  { name: "Nail Artist Services", group: "beauty", image: "/static/images/categories/nails.jpg", tag: "Nail Studio", desc: "Nail extensions, gel nails, acrylics, nail art, French tips, bridal nail art, refilling & manicure." },
  { name: "Cleaning Services", group: "home", image: "/static/images/categories/cleaning.svg", tag: "Home Care", desc: "Full home cleaning, kitchen & bathroom deep cleaning, sofa, carpet, window & move-in/move-out cleaning." },
  { name: "Cooking Services", group: "lifestyle", image: "/static/images/categories/cooking.jpg", tag: "Multi-Day & Daily", desc: "Daily home cook, wedding cook, function cook, private chef, birthday party, festival & catering assistance." },
  { name: "Home Tutor Services", group: "lifestyle", image: "/static/images/categories/tutor.svg", tag: "Education", desc: "Primary & secondary tutors, Maths, Science, English, Computer Science, coding, exam prep & online tuition." },
  { name: "Driver Services", group: "lifestyle", image: "/static/images/categories/driver.svg", tag: "Travel & Multi-Day", desc: "Personal driver, outstation trip, wedding function, family trip, local city, full-day & multi-day driver." },
  { name: "Electrician", group: "technical", image: "/static/images/categories/electrician.svg", tag: "Home Technical", desc: "Wiring & rewiring, switchboards, ceiling fans, inverter/UPS setup & short-circuit repairs." },
  { name: "Plumber", group: "technical", image: "/static/images/categories/plumber.svg", tag: "Home Technical", desc: "Pipe leakage repair, tap & shower installation, water tank cleaning & drainage clearing." },
  { name: "AC Technician", group: "technical", image: "/static/images/categories/ac_technician.svg", tag: "Home Technical", desc: "Split/window AC servicing, gas refilling, installation, PCB & compressor troubleshooting." },
  { name: "Carpenter", group: "technical", image: "/static/images/categories/carpenter.svg", tag: "Home Technical", desc: "Furniture assembly, door locks, modular kitchen fittings & wooden partition paneling." },
  { name: "Painter", group: "technical", image: "/static/images/categories/painter.svg", tag: "Home Technical", desc: "Interior wall painting, exterior weatherproof coating, waterproofing & wood polish." },
  { name: "Computer Technician", group: "technical", image: "/static/images/categories/computer_tech.svg", tag: "Tech Support", desc: "OS installation, SSD/RAM upgrades, laptop screen/keyboard repair & Wi-Fi networking." },
  { name: "Appliance Repair", group: "technical", image: "/static/images/categories/appliance_repair.svg", tag: "Home Technical", desc: "Washing machine, refrigerator cooling, microwave, induction & RO water purifier repair." },
  { name: "Home Repair", group: "technical", image: "/static/images/categories/home_repair.svg", tag: "Home Maintenance", desc: "Tile & masonry patchwork, roof leakage repair, curtain mounting & general handyman service." }
];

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
    window.location.href = `/login.html?redirect=${encodeURIComponent(window.location.pathname + window.location.search)}`;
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
    ...(options.headers || {})
  };
  if (!(options.body instanceof FormData) && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }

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
  return `₹${Number(amount).toLocaleString("en-IN")}`;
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

function formatDetailsSummary(detailsObj) {
  if (!detailsObj || typeof detailsObj !== "object") return "";
  const entries = Object.entries(detailsObj).filter(([, v]) => v !== null && v !== "" && v !== undefined);
  if (entries.length === 0) return "";
  return entries.map(([k, v]) => {
    const label = k.replace(/_/g, " ").replace(/\b\w/g, c => c.toUpperCase());
    return `<span class="category-sub-pill"><strong>${label}:</strong> ${v}</span>`;
  }).join(" ");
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
          Hello, <strong>${user.full_name.split(" ")[0]}</strong>
          <span style="font-size: 0.72rem; background: var(--bg-subtle); padding: 2px 7px; border-radius: 4px; text-transform: uppercase;">${role}</span>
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

function toggleMobileNav() {
  const navLinks = document.querySelector(".nav-links");
  if (navLinks) {
    navLinks.classList.toggle("open");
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
