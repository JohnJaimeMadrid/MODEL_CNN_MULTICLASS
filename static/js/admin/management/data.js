// --- State ---
let currentClassId   = null;
let currentClassName = "";
let currentType      = "training";
let currentPage      = 1;
let totalPages       = 1;
let selectedFiles    = [];

// --- Init ---
document.addEventListener("DOMContentLoaded", () => {
    loadClassOptions();
    setupDropZone();
});

// --- Class Selector ---

async function loadClassOptions() {
    const res  = await fetch("/admin/classes/?limit=100", { credentials: "include" });
    const data = await res.json();
    const sel  = document.getElementById("classSelect");

    data.items.forEach(cls => {
        const opt   = document.createElement("option");
        opt.value   = cls.id;
        opt.textContent = cls.name;
        sel.appendChild(opt);
    });
}

function onClassChange() {
    const sel = document.getElementById("classSelect");
    if (!sel.value) {
        currentClassId   = null;
        currentClassName = "";
        resetView();
        return;
    }
    currentClassId   = parseInt(sel.value);
    currentClassName = sel.options[sel.selectedIndex].text;
    currentPage      = 1;

    document.getElementById("navClassName").textContent = currentClassName;
    document.getElementById("statsPanel").classList.remove("hidden");
    document.getElementById("uploadPanel").classList.remove("hidden");

    loadStats();
    loadImages();
}

function resetView() {
    document.getElementById("navClassName").textContent = "None selected";
    document.getElementById("statsPanel").classList.add("hidden");
    document.getElementById("uploadPanel").classList.add("hidden");
    document.getElementById("emptyState").classList.remove("hidden");
    document.getElementById("emptyMsg").textContent = "Select a class to view its images";
    document.getElementById("gridContent").classList.add("hidden");
    document.getElementById("gridContent").innerHTML = "";
    document.getElementById("paginationInfo").textContent = "No entries";
    document.getElementById("paginationButtons").innerHTML = "";
    document.getElementById("gridTotal").textContent = "";
}

// --- Stats ---

async function loadStats() {
    if (!currentClassId) return;
    const res  = await fetch(`/admin/data/stats/${currentClassId}`, { credentials: "include" });
    const data = await res.json();

    document.getElementById("statTraining").textContent  = data.training_count;
    document.getElementById("statTest").textContent      = data.test_count;
    document.getElementById("tabTrainingCount").textContent = data.training_count;
    document.getElementById("tabTestCount").textContent     = data.test_count;
}

// --- Images ---

async function loadImages() {
    if (!currentClassId) return;

    const params = new URLSearchParams({
        class_id: currentClassId,
        type:     currentType,
        page:     currentPage,
        limit:    20,
    });

    const res  = await fetch(`/admin/data/?${params}`, { credentials: "include" });
    const data = await res.json();

    totalPages = data.pages;

    const total = data.total;
    document.getElementById("gridTotal").textContent =
        total === 0 ? "" : `${total} image${total !== 1 ? "s" : ""}`;

    if (data.items.length === 0) {
        document.getElementById("gridContent").classList.add("hidden");
        document.getElementById("emptyState").classList.remove("hidden");
        document.getElementById("emptyMsg").textContent = `No ${currentType} images for this class`;
    } else {
        document.getElementById("emptyState").classList.add("hidden");
        document.getElementById("gridContent").classList.remove("hidden");
        renderGrid(data.items);
    }

    renderPagination(total);
}

function renderGrid(items) {
    const grid = document.getElementById("gridContent");
    grid.innerHTML = items.map(img => {
        const filename = img.image_url.split("/").pop();
        const date     = img.uploaded_at
            ? new Date(img.uploaded_at).toLocaleDateString()
            : "";
        return `
        <div class="bg-gray-800/50 border border-gray-700/50 rounded-xl overflow-hidden group">
            <div class="aspect-square bg-gray-900 overflow-hidden">
                <img
                    src="${img.image_url}"
                    alt="${filename}"
                    class="w-full h-full object-cover group-hover:scale-105 transition-transform duration-200"
                    onerror="this.parentElement.innerHTML='<div class=\\'flex items-center justify-center h-full text-gray-600 text-xs\\'>No preview</div>'"
                />
            </div>
            <div class="p-2">
                <p class="text-[10px] text-gray-500 truncate font-mono" title="${filename}">${filename}</p>
                <p class="text-[10px] text-gray-600 mt-0.5">${date}</p>
                <button
                    onclick="deleteImage(${img.id})"
                    class="mt-2 w-full text-[10px] py-1 rounded bg-red-900/20 text-red-400 border border-red-900/30 hover:bg-red-900/40 transition"
                >
                    Delete
                </button>
            </div>
        </div>`;
    }).join("");
}

function renderPagination(total) {
    const limit      = 20;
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
    loadImages();
}

// --- Tab Switching ---

function switchTab(type) {
    currentType = type;
    currentPage = 1;

    const isTraining = type === "training";

    document.getElementById("tabTraining").className =
        `px-4 py-1.5 rounded-md text-sm font-medium transition-all ${isTraining ? "bg-blue-600 text-white" : "text-gray-400 hover:text-white"}`;
    document.getElementById("tabTest").className =
        `px-4 py-1.5 rounded-md text-sm font-medium transition-all ${!isTraining ? "bg-purple-600 text-white" : "text-gray-400 hover:text-white"}`;

    setSidebarType(type);
    loadImages();
}

function setSidebarType(type) {
    currentType = type;

    const isTraining = type === "training";
    document.getElementById("toggleTraining").className =
        `flex-1 py-1.5 transition text-xs font-medium ${isTraining ? "bg-blue-600 text-white" : "bg-gray-800 text-gray-400 hover:bg-gray-700"}`;
    document.getElementById("toggleTest").className =
        `flex-1 py-1.5 transition text-xs font-medium ${!isTraining ? "bg-purple-600 text-white" : "bg-gray-800 text-gray-400 hover:bg-gray-700"}`;

    // Sync tabs with sidebar toggle
    document.getElementById("tabTraining").className =
        `px-4 py-1.5 rounded-md text-sm font-medium transition-all ${isTraining ? "bg-blue-600 text-white" : "text-gray-400 hover:text-white"}`;
    document.getElementById("tabTest").className =
        `px-4 py-1.5 rounded-md text-sm font-medium transition-all ${!isTraining ? "bg-purple-600 text-white" : "text-gray-400 hover:text-white"}`;

    if (currentClassId) { currentPage = 1; loadImages(); }
}

// --- Upload ---

function setupDropZone() {
    const zone = document.getElementById("dropZone");

    zone.addEventListener("dragover", e => {
        e.preventDefault();
        zone.classList.add("border-blue-400", "bg-blue-500/10");
    });

    zone.addEventListener("dragleave", () => {
        zone.classList.remove("border-blue-400", "bg-blue-500/10");
    });

    zone.addEventListener("drop", e => {
        e.preventDefault();
        zone.classList.remove("border-blue-400", "bg-blue-500/10");
        handleFileSelect(e.dataTransfer.files);
    });
}

function handleFileSelect(files) {
    selectedFiles = Array.from(files).filter(f => f.type.startsWith("image/"));
    const countEl = document.getElementById("fileCount");
    const btn     = document.getElementById("uploadBtn");

    if (selectedFiles.length === 0) {
        countEl.textContent = "No valid image files selected";
        btn.disabled = true;
    } else {
        countEl.textContent = `${selectedFiles.length} file${selectedFiles.length !== 1 ? "s" : ""} selected`;
        btn.disabled = false;
    }
}

async function uploadImages() {
    if (!currentClassId || selectedFiles.length === 0) return;

    const btn     = document.getElementById("uploadBtn");
    const errorEl = document.getElementById("uploadError");
    errorEl.classList.add("hidden");
    btn.disabled   = true;
    btn.textContent = "Uploading...";

    const form = new FormData();
    form.append("class_id", currentClassId);
    form.append("type",     currentType);
    selectedFiles.forEach(f => form.append("files", f));

    try {
        const res = await fetch("/admin/data/upload", {
            method:      "POST",
            credentials: "include",
            body:        form,
        });

        if (!res.ok) {
            const data = await res.json();
            errorEl.textContent = data.detail || "Upload failed";
            errorEl.classList.remove("hidden");
            return;
        }

        // Clear selection and refresh
        selectedFiles = [];
        document.getElementById("fileInput").value   = "";
        document.getElementById("fileCount").textContent = "No files selected";
        currentPage = 1;
        loadStats();
        loadImages();

    } catch {
        errorEl.textContent = "Network error during upload";
        errorEl.classList.remove("hidden");
    } finally {
        btn.disabled    = false;
        btn.textContent = "Upload";
    }
}

// --- Delete ---

async function deleteImage(id) {
    if (!confirm("Delete this image? This cannot be undone.")) return;

    const res = await fetch(`/admin/data/${id}?type=${currentType}`, {
        method:      "DELETE",
        credentials: "include",
    });

    if (!res.ok && res.status !== 204) {
        alert("Failed to delete image");
        return;
    }

    // Step back if last item on page
    if (currentPage > 1) {
        const cards = document.getElementById("gridContent").children;
        if (cards.length === 1) currentPage--;
    }

    loadStats();
    loadImages();
}
