// --- State ---
let currentPage   = 1;
let currentSearch = "";
let totalPages    = 1;
let selfId        = null;

// --- Init ---
document.addEventListener("DOMContentLoaded", async () => {
    await loadSelf();
    loadStats();
    loadUsers();

    let debounceTimer;
    document.getElementById("userSearch").addEventListener("input", e => {
        clearTimeout(debounceTimer);
        debounceTimer = setTimeout(() => {
            currentSearch = e.target.value.trim();
            currentPage   = 1;
            loadUsers();
        }, 300);
    });
});

async function loadSelf() {
    const res  = await fetch("/auth/me", { credentials: "include" });
    const data = await res.json();
    selfId = data.id;
}

// --- Stats ---

async function loadStats() {
    const res  = await fetch("/admin/users/stats", { credentials: "include" });
    const data = await res.json();

    document.getElementById("statTotal").textContent      = data.total;
    document.getElementById("statAdmin").textContent      = data.admin;
    document.getElementById("statRegistered").textContent = data.registered;
    document.getElementById("statGuest").textContent      = data.guest;
    document.getElementById("totalCount").textContent     = data.total;
}

// --- List ---

async function loadUsers() {
    const params = new URLSearchParams({ page: currentPage, limit: 10, search: currentSearch });
    const res    = await fetch(`/admin/users/?${params}`, { credentials: "include" });
    const data   = await res.json();

    totalPages = data.pages;
    renderTable(data.items);
    renderPagination(data.total);
}

function roleBadge(role) {
    const styles = {
        admin:      "bg-red-900/30 text-red-400 border-red-800/50",
        registered: "bg-blue-900/30 text-blue-400 border-blue-800/50",
        guest:      "bg-gray-800/50 text-gray-400 border-gray-700/50",
    };
    const cls = styles[role] || styles.guest;
    return `<span class="px-2 py-0.5 rounded text-[11px] border ${cls}">${role}</span>`;
}

function renderTable(items) {
    const tbody = document.getElementById("userTableBody");

    if (!items.length) {
        tbody.innerHTML = `
            <tr>
                <td colspan="6" class="px-6 py-12 text-center text-gray-500 text-sm">No users found</td>
            </tr>`;
        return;
    }

    tbody.innerHTML = items.map(u => {
        const isSelf    = u.id === selfId;
        const joined    = u.created_at ? new Date(u.created_at).toLocaleDateString() : "—";
        const actionsCls = isSelf ? "opacity-40 cursor-not-allowed" : "";
        const disabledAttr = isSelf ? "disabled" : "";

        return `
        <tr class="hover:bg-gray-800/20 transition-colors">
            <td class="px-6 py-4 font-mono text-gray-500">#${String(u.id).padStart(3, "0")}</td>
            <td class="px-6 py-4 font-medium text-gray-200">
                ${u.username}
                ${isSelf ? '<span class="ml-2 text-[10px] text-gray-600 italic">you</span>' : ""}
            </td>
            <td class="px-6 py-4 text-gray-400 text-sm">${u.email || "—"}</td>
            <td class="px-6 py-4">${roleBadge(u.role)}</td>
            <td class="px-6 py-4 text-gray-500 text-sm">${joined}</td>
            <td class="px-6 py-4 text-right space-x-2">
                <button onclick="${isSelf ? "" : `openRoleModal(${u.id}, '${u.role}')`}"
                    ${disabledAttr}
                    class="text-blue-500 hover:underline transition px-2 text-sm ${actionsCls}">
                    Role
                </button>
                <button onclick="${isSelf ? "" : `deleteUser(${u.id}, '${u.username}')`}"
                    ${disabledAttr}
                    class="text-gray-400 hover:text-red-500 transition px-2 text-sm ${actionsCls}">
                    Delete
                </button>
            </td>
        </tr>`;
    }).join("");
}

function renderPagination(total) {
    const limit      = 10;
    const startEntry = Math.min((currentPage - 1) * limit + 1, total);
    const endEntry   = Math.min(currentPage * limit, total);

    document.getElementById("paginationInfo").textContent =
        total === 0 ? "No entries" : `Showing ${startEntry} to ${endEntry} of ${total} entries`;

    const container = document.getElementById("paginationButtons");
    if (totalPages <= 1) { container.innerHTML = ""; return; }

    const maxShow = 5;
    let start = Math.max(1, currentPage - 2);
    let end   = Math.min(totalPages, start + maxShow - 1);
    if (end - start < maxShow - 1) start = Math.max(1, end - maxShow + 1);

    const range = [];
    for (let i = start; i <= end; i++) range.push(i);

    container.innerHTML = `
        <button onclick="changePage(${currentPage - 1})"
            ${currentPage === 1 ? "disabled" : ""}
            class="px-3 py-1 bg-gray-800 border border-gray-700 rounded hover:bg-gray-700 disabled:opacity-50 text-sm">
            Previous
        </button>
        ${range.map(p => `
            <button onclick="changePage(${p})"
                class="px-3 py-1 border rounded text-sm ${p === currentPage
                    ? "bg-blue-600 border-blue-500"
                    : "bg-gray-800 border-gray-700 hover:bg-gray-700"}">
                ${p}
            </button>
        `).join("")}
        <button onclick="changePage(${currentPage + 1})"
            ${currentPage === totalPages ? "disabled" : ""}
            class="px-3 py-1 bg-gray-800 border border-gray-700 rounded hover:bg-gray-700 disabled:opacity-50 text-sm">
            Next
        </button>`;
}

function changePage(page) {
    if (page < 1 || page > totalPages) return;
    currentPage = page;
    loadUsers();
}

// --- Role Modal ---

function openRoleModal(id, role) {
    document.getElementById("editUserId").value    = id;
    document.getElementById("editUserRole").value  = role;
    document.getElementById("roleError").classList.add("hidden");
    document.getElementById("roleModal").classList.remove("hidden");
}

function closeRoleModal() {
    document.getElementById("roleModal").classList.add("hidden");
}

document.addEventListener("DOMContentLoaded", () => {
    document.getElementById("roleModal").addEventListener("click", e => {
        if (e.target === document.getElementById("roleModal")) closeRoleModal();
    });
});

async function submitRoleChange() {
    const id      = document.getElementById("editUserId").value;
    const role    = document.getElementById("editUserRole").value;
    const errorEl = document.getElementById("roleError");
    errorEl.classList.add("hidden");

    const res = await fetch(`/admin/users/${id}`, {
        method:      "PATCH",
        credentials: "include",
        headers:     { "Content-Type": "application/json" },
        body:        JSON.stringify({ role }),
    });

    if (!res.ok) {
        const data = await res.json();
        errorEl.textContent = data.detail || "Failed to update role";
        errorEl.classList.remove("hidden");
        return;
    }

    closeRoleModal();
    loadStats();
    loadUsers();
}

// --- Delete ---

async function deleteUser(id, username) {
    if (!confirm(`Delete user "${username}"? This cannot be undone.`)) return;

    const res = await fetch(`/admin/users/${id}`, {
        method:      "DELETE",
        credentials: "include",
    });

    if (!res.ok && res.status !== 204) {
        const data = await res.json().catch(() => ({}));
        alert(data.detail || "Failed to delete user");
        return;
    }

    if (currentPage > 1) {
        const rows = document.getElementById("userTableBody").querySelectorAll("tr");
        if (rows.length === 1) currentPage--;
    }

    loadStats();
    loadUsers();
}
