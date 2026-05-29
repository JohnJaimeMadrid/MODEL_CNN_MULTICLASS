// --- State ---
let currentPage  = 1;
let totalPages   = 1;
let pollInterval = null;
let _allClasses  = [];

// --- Init ---
document.addEventListener("DOMContentLoaded", () => {
    loadRuns();
});

// --- Class Selection Modal ---

async function openClassModal() {
    const list = document.getElementById("classCheckboxList");
    list.innerHTML = `<p class="text-sm text-gray-500 py-4 text-center">Loading classes…</p>`;
    document.getElementById("classSelectionError").classList.add("hidden");
    document.getElementById("classModal").classList.remove("hidden");

    const res = await fetch("/admin/classes/?page=1&limit=200", { credentials: "include" });
    if (!res.ok) {
        list.innerHTML = `<p class="text-sm text-red-400 py-4 text-center">Failed to load classes.</p>`;
        return;
    }
    const data = await res.json();
    _allClasses = data.items || [];

    if (_allClasses.length === 0) {
        list.innerHTML = `<p class="text-sm text-gray-400 py-4 text-center">No classes found. Add classes first.</p>`;
        return;
    }

    list.innerHTML = _allClasses.map(cls => `
        <label class="flex items-center gap-3 cursor-pointer hover:bg-gray-800/40 px-2 py-1.5 rounded transition-colors">
            <input type="checkbox" value="${cls.name}" checked
                class="accent-purple-500 w-4 h-4 shrink-0">
            <span class="text-sm text-gray-200 flex-1">${cls.name}</span>
            <span class="text-xs text-gray-500">${cls.image_count} imgs</span>
        </label>
    `).join("");
}

function closeClassModal() {
    document.getElementById("classModal").classList.add("hidden");
}

function selectAllClasses(checked) {
    document.querySelectorAll("#classCheckboxList input[type=checkbox]")
        .forEach(cb => cb.checked = checked);
}

async function confirmAndTrain() {
    const selected = [
        ...document.querySelectorAll("#classCheckboxList input[type=checkbox]:checked")
    ].map(cb => cb.value);

    if (selected.length < 2) {
        document.getElementById("classSelectionError").classList.remove("hidden");
        return;
    }
    document.getElementById("classSelectionError").classList.add("hidden");
    closeClassModal();
    await triggerTraining(selected);
}

// --- Trigger training ---

async function triggerTraining(selected_classes) {
    const btn = document.getElementById("trainBtn");
    btn.disabled    = true;
    btn.textContent = "Starting…";

    const res = await fetch("/admin/training/run", {
        method:      "POST",
        credentials: "include",
        headers:     { "Content-Type": "application/json" },
        body:        JSON.stringify({ selected_classes }),
    });

    if (res.status === 409) {
        showToast("A training run is already in progress", "warn");
        btn.disabled    = false;
        btn.textContent = "Start Training";
        return;
    }
    if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        showToast(data.detail || "Failed to start training", "error");
        btn.disabled    = false;
        btn.textContent = "Start Training";
        return;
    }

    showToast("Training started — page will update automatically", "ok");
    currentPage = 1;
    loadRuns();
}

// --- Load runs ---

async function loadRuns() {
    const params = new URLSearchParams({ page: currentPage, limit: 10 });
    const res    = await fetch(`/admin/training/runs?${params}`, { credentials: "include" });
    if (!res.ok) return;
    const data = await res.json();

    totalPages = data.pages;
    renderTable(data.items);
    renderPagination(data.total);
    updateModelStatus(data.items);
    managePolling(data.items);
}

// --- Table ---

function renderTable(items) {
    const tbody = document.getElementById("runsBody");
    if (items.length === 0) {
        tbody.innerHTML = `
            <tr>
                <td colspan="9" class="py-10 text-center text-gray-500 text-sm">
                    No training runs yet. Click "Start Training" to begin.
                </td>
            </tr>`;
        return;
    }

    tbody.innerHTML = items.map(run => {
        const started  = run.started_at  ? new Date(run.started_at).toLocaleString()  : "—";
        const finished = run.finished_at ? new Date(run.finished_at).toLocaleString() : "—";
        const duration = run.started_at && run.finished_at
            ? formatDuration(new Date(run.started_at), new Date(run.finished_at))
            : "—";
        const accuracy = run.accuracy != null ? (run.accuracy * 100).toFixed(1) + "%" : "—";
        const epochs   = run.epochs_run ?? "—";
        const details  = `<a href="/admin/models/${run.id}"
            class="text-xs text-blue-400 hover:text-blue-300 hover:underline transition-colors">Details →</a>`;

        return `
        <tr class="border-t border-gray-800 hover:bg-gray-800/30 transition-colors">
            <td class="px-4 py-3 text-sm text-gray-400">#${run.id}</td>
            <td class="px-4 py-3">${statusBadge(run.status)}</td>
            <td class="px-4 py-3 text-sm text-gray-300">${run.triggered_by_username}</td>
            <td class="px-4 py-3 text-sm text-gray-400">${started}</td>
            <td class="px-4 py-3 text-sm text-gray-400">${finished}</td>
            <td class="px-4 py-3 text-sm text-gray-400">${duration}</td>
            <td class="px-4 py-3 text-sm text-gray-300">${accuracy}</td>
            <td class="px-4 py-3 text-sm text-gray-400">${epochs}</td>
            <td class="px-4 py-3">${details}</td>
        </tr>`;
    }).join("");
}

function statusBadge(status) {
    const map = {
        pending: "bg-yellow-900/30 text-yellow-400 border-yellow-800/40",
        running: "bg-blue-900/30   text-blue-400   border-blue-800/40",
        done:    "bg-green-900/30  text-green-400  border-green-800/40",
        failed:  "bg-red-900/30    text-red-400    border-red-800/40",
    };
    const cls   = map[status] || "bg-gray-800 text-gray-400 border-gray-700";
    const label = status.charAt(0).toUpperCase() + status.slice(1);
    const pulse = status === "running" ? " animate-pulse" : "";
    return `<span class="inline-block px-2 py-0.5 rounded text-xs border font-medium${pulse} ${cls}">${label}</span>`;
}

function formatDuration(start, end) {
    const s = Math.round((end - start) / 1000);
    if (s < 60)   return `${s}s`;
    if (s < 3600) return `${Math.floor(s / 60)}m ${s % 60}s`;
    return `${Math.floor(s / 3600)}h ${Math.floor((s % 3600) / 60)}m`;
}

// --- Model status card ---

function updateModelStatus(items) {
    const lastDone = items.find(r => r.status === "done");
    const statusEl = document.getElementById("modelStatusText");
    const dateEl   = document.getElementById("modelStatusDate");
    const dotEl    = document.getElementById("modelStatusDot");

    if (lastDone) {
        statusEl.textContent = "Model available";
        dateEl.textContent   = `Last trained: ${new Date(lastDone.finished_at).toLocaleString()}`;
        dotEl.className      = "w-2.5 h-2.5 rounded-full bg-green-500";
    } else {
        statusEl.textContent = "No model trained yet";
        dateEl.textContent   = "Run training to generate a model";
        dotEl.className      = "w-2.5 h-2.5 rounded-full bg-gray-600";
    }

    const hasActive = items.some(r => r.status === "pending" || r.status === "running");
    const btn = document.getElementById("trainBtn");
    btn.disabled    = hasActive;
    btn.textContent = hasActive ? "Training in progress…" : "Start Training";
}

// --- Polling ---

function managePolling(items) {
    const hasActive = items.some(r => r.status === "pending" || r.status === "running");
    if (hasActive && !pollInterval) {
        pollInterval = setInterval(loadRuns, 5000);
    } else if (!hasActive && pollInterval) {
        clearInterval(pollInterval);
        pollInterval = null;
    }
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
    loadRuns();
}

// --- Toast ---

function showToast(message, type = "ok") {
    const colours = {
        ok:    "bg-green-900/80 border-green-700 text-green-300",
        warn:  "bg-yellow-900/80 border-yellow-700 text-yellow-300",
        error: "bg-red-900/80 border-red-700 text-red-300",
    };
    const toast = document.createElement("div");
    toast.className = `fixed bottom-6 right-6 px-4 py-3 rounded-lg border text-sm shadow-xl z-50 transition-opacity ${colours[type] || colours.ok}`;
    toast.textContent = message;
    document.body.appendChild(toast);
    setTimeout(() => { toast.style.opacity = "0"; setTimeout(() => toast.remove(), 400); }, 3500);
}
