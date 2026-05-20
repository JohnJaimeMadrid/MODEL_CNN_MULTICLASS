// --- State ---
let currentPage = 1;
let totalPages  = 1;

// --- Init ---
document.addEventListener("DOMContentLoaded", loadHistory);

// --- Load ---

async function loadHistory() {
    const params = new URLSearchParams({ page: currentPage, limit: 10 });
    const res    = await fetch(`/predict/history?${params}`, { credentials: "include" });

    if (res.status === 401 || res.status === 403) {
        window.location.href = "/auth/login";
        return;
    }
    if (!res.ok) return;

    const data = await res.json();
    totalPages = data.pages;
    renderTable(data.items);
    renderPagination(data.total);
}

// --- Table ---

function renderTable(items) {
    const tbody = document.getElementById("historyBody");

    if (items.length === 0) {
        document.getElementById("emptyState").classList.remove("hidden");
        document.getElementById("tableWrapper").classList.add("hidden");
        document.getElementById("paginationInfo").textContent  = "No entries";
        document.getElementById("paginationButtons").innerHTML = "";
        return;
    }

    document.getElementById("emptyState").classList.add("hidden");
    document.getElementById("tableWrapper").classList.remove("hidden");

    tbody.innerHTML = items.map(p => {
        const date = p.created_at ? new Date(p.created_at).toLocaleString() : "—";
        return `
        <tr class="border-t border-gray-800 hover:bg-gray-800/30 transition-colors">
            <td class="px-4 py-3 text-sm text-gray-400">${date}</td>
            <td class="px-4 py-3 text-sm font-medium text-white">${p.predicted_class}</td>
            <td class="px-4 py-3">${confidenceBadge(p.confidence)}</td>
        </tr>`;
    }).join("");
}

function confidenceBadge(confidence) {
    let cls;
    if (confidence >= 80)      cls = "bg-green-900/30  text-green-400  border-green-800/40";
    else if (confidence >= 50) cls = "bg-yellow-900/30 text-yellow-400 border-yellow-800/40";
    else                       cls = "bg-red-900/30    text-red-400    border-red-800/40";
    return `<span class="inline-block px-2 py-0.5 rounded text-xs border font-medium ${cls}">${confidence.toFixed(1)}%</span>`;
}

// --- Pagination ---

function renderPagination(total) {
    const limit      = 10;
    const startEntry = total === 0 ? 0 : Math.min((currentPage - 1) * limit + 1, total);
    const endEntry   = Math.min(currentPage * limit, total);

    document.getElementById("paginationInfo").textContent =
        total === 0 ? "No entries" : `Showing ${startEntry}–${endEntry} of ${total}`;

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
    loadHistory();
}
