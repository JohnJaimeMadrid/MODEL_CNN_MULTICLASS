// --- State ---
let currentPage   = 1;
let currentSearch = "";
let totalPages    = 1;

// --- Init ---
document.addEventListener("DOMContentLoaded", () => {
    loadClasses();

    // Search with debounce — waits 300ms after typing stops
    let debounceTimer;
    document.getElementById("classSearch").addEventListener("input", e => {
        clearTimeout(debounceTimer);
        debounceTimer = setTimeout(() => {
            currentSearch = e.target.value.trim();
            currentPage   = 1;
            loadClasses();
        }, 300);
    });
});

// --- Fetch & Render ---
async function loadClasses() {
    const params = new URLSearchParams({
        page:   currentPage,
        limit:  10,
        search: currentSearch
    });

    const res  = await fetch(`/admin/classes/?${params}`, { credentials: "include" });
    const data = await res.json();

    totalPages = data.pages;

    document.getElementById("totalCount").textContent = data.total;
    renderTable(data.items);
    renderPagination(data.total);
}

function renderTable(items) {
    const tbody = document.getElementById("classTableBody");

    if (!items.length) {
        tbody.innerHTML = `
            <tr>
                <td colspan="4" class="px-6 py-12 text-center text-gray-500 text-sm">
                    No classes found
                </td>
            </tr>`;
        return;
    }

    tbody.innerHTML = items.map(cls => `
        <tr class="hover:bg-gray-800/20 transition-colors">
            <td class="px-6 py-4 font-mono text-gray-500">#${String(cls.id).padStart(3, "0")}</td>
            <td class="px-6 py-4 font-medium text-gray-200">${cls.name}</td>
            <td class="px-6 py-4">
                <span class="px-2 py-1 bg-blue-900/30 text-blue-400 rounded-md text-[11px] border border-blue-800/50">
                    ${cls.image_count} Images
                </span>
            </td>
            <td class="px-6 py-4 text-right space-x-2">
                <button onclick="openEditModal(${cls.id}, '${cls.name}')"
                    class="text-blue-500 hover:underline transition px-2 text-sm">
                    Edit
                </button>
                <button onclick="deleteClass(${cls.id}, '${cls.name}')"
                    class="text-gray-400 hover:text-red-500 transition px-2 text-sm">
                    Delete
                </button>
            </td>
        </tr>
    `).join("");
}

function renderPagination(total) {
    const limit      = 10;
    const startEntry = Math.min((currentPage - 1) * limit + 1, total);
    const endEntry   = Math.min(currentPage * limit, total);

    document.querySelector(".p-6.border-t span").textContent =
        total === 0 ? "No entries" : `Showing ${startEntry} to ${endEntry} of ${total} entries`;

    const container = document.querySelector(".flex.gap-2:last-child");

    // Build page buttons — show max 5 pages around current
    const range   = [];
    const maxShow = 5;
    let   start   = Math.max(1, currentPage - 2);
    let   end     = Math.min(totalPages, start + maxShow - 1);
    if (end - start < maxShow - 1) start = Math.max(1, end - maxShow + 1);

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
        </button>
    `;
}

function changePage(page) {
    if (page < 1 || page > totalPages) return;
    currentPage = page;
    loadClasses();
}

// --- Create ---
async function createClass() {
    const name    = document.getElementById("newClassName").value.trim();
    const errorEl = document.getElementById("createError");
    errorEl.classList.add("hidden");

    if (!name) return;

    const res  = await fetch("/admin/classes/", {
        method:      "POST",
        credentials: "include",
        headers:     { "Content-Type": "application/json" },
        body:        JSON.stringify({ name })
    });

    if (!res.ok) {
        const data = await res.json();
        errorEl.textContent = data.detail || "Failed to create class";
        errorEl.classList.remove("hidden");
        return;
    }

    document.getElementById("newClassName").value = "";
    currentPage = 1;
    loadClasses();
}

// --- Edit ---
function openEditModal(id, name) {
    document.getElementById("editClassId").value    = id;
    document.getElementById("editClassName").value  = name;
    document.getElementById("editError").classList.add("hidden");
    document.getElementById("editModal").classList.remove("hidden");
}

function closeEditModal() {
    document.getElementById("editModal").classList.add("hidden");
}

async function submitEdit() {
    const id      = document.getElementById("editClassId").value;
    const name    = document.getElementById("editClassName").value.trim();
    const errorEl = document.getElementById("editError");
    errorEl.classList.add("hidden");

    if (!name) return;

    const res = await fetch(`/admin/classes/${id}`, {
        method:      "PATCH",
        credentials: "include",
        headers:     { "Content-Type": "application/json" },
        body:        JSON.stringify({ name })
    });

    if (!res.ok) {
        const data = await res.json();
        errorEl.textContent = data.detail || "Failed to update class";
        errorEl.classList.remove("hidden");
        return;
    }

    closeEditModal();
    loadClasses();
}

// Close modal on backdrop click
document.getElementById("editModal").addEventListener("click", e => {
    if (e.target === document.getElementById("editModal")) closeEditModal();
});

// --- Delete ---
async function deleteClass(id, name) {
    if (!confirm(`Delete class "${name}" and all its images? This cannot be undone.`)) return;

    const res = await fetch(`/admin/classes/${id}`, {
        method:      "DELETE",
        credentials: "include"
    });

    if (!res.ok && res.status !== 204) {
        alert("Failed to delete class");
        return;
    }

    // If we deleted the last item on this page, go back one
    if (currentPage > 1) {
        const tbody = document.getElementById("classTableBody");
        if (tbody.querySelectorAll("tr").length === 1) currentPage--;
    }

    loadClasses();
}