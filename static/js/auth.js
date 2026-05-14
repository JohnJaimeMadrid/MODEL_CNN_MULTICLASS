// --- Token helpers ---

function saveToken(token, role) {
    localStorage.setItem("token", token);
    localStorage.setItem("role", role);
}

function getToken() {
    return localStorage.getItem("token");
}

function clearToken() {
    localStorage.removeItem("token");
    localStorage.removeItem("role");
}

// Attach token to every fetch automatically
function authFetch(url, options = {}) {
    const token = getToken();
    return fetch(url, {
        ...options,
        headers: {
            "Content-Type": "application/json",
            ...(token ? { "Authorization": `Bearer ${token}` } : {}),
            ...options.headers,
        }
    });
}

// --- Handlers ---

async function handleLogin() {
    const email    = document.getElementById("email").value;
    const password = document.getElementById("password").value;
    const errorEl  = document.getElementById("error");

    const res = await fetch("/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password })
    });

    const data = await res.json();

    if (!res.ok) {
        errorEl.textContent = data.detail || "Login failed";
        errorEl.classList.remove("hidden");
        return;
    }

    saveToken(data.access_token, data.role);
    redirectByRole(data.role);
}

async function handleRegister() {
    const email    = document.getElementById("email").value;
    const username = document.getElementById("username").value;
    const password = document.getElementById("password").value;
    const errorEl  = document.getElementById("error");

    const res = await fetch("/auth/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password, username })
    });

    const data = await res.json();

    if (!res.ok) {
        errorEl.textContent = data.detail || "Registration failed";
        errorEl.classList.remove("hidden");
        return;
    }

    saveToken(data.access_token, data.role);
    redirectByRole(data.role);
}

function redirectByRole(role) {
    if (role === "admin")           window.location.href = "/admin/panel";
    else if (role === "registered") window.location.href = "/dashboard";
    else                            window.location.href = "/";
}

function logout() {
    clearToken();
    window.location.href = "/auth/login";
}