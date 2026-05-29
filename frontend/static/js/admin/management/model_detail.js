// --- State ---
let runData      = null;
let pollTimer    = null;
let activeTab    = "status";
const _loaded    = new Set();
let cameraStream = null;

// --- Init ---
document.addEventListener("DOMContentLoaded", init);

function init() {
    switchTab("status");
    loadRun();
}

// --- Run data ---

async function loadRun() {
    const res = await fetch(`/admin/training/runs/${RUN_ID}`, { credentials: "include" });
    if (!res.ok) {
        showToast("Failed to load run data", "error");
        return;
    }
    const prevStatus = runData?.status;
    runData = await res.json();

    renderHeader(runData);
    managePolling(runData);

    // Refresh current tab when status transitions to done
    if (prevStatus !== runData.status) {
        _loaded.delete(activeTab);
        loadTabData(activeTab);
    }
}

function renderHeader(run) {
    document.getElementById("headerBadge").innerHTML    = statusBadge(run.status);
    document.getElementById("headerUser").textContent   = run.triggered_by_username;
    document.getElementById("headerStarted").textContent  = run.started_at  ? new Date(run.started_at).toLocaleString()  : "—";
    document.getElementById("headerFinished").textContent = run.finished_at ? new Date(run.finished_at).toLocaleString() : "—";
    document.getElementById("headerDuration").textContent =
        run.started_at && run.finished_at
            ? formatDuration(new Date(run.started_at), new Date(run.finished_at))
            : "—";

    const classContainer = document.getElementById("headerClasses");
    if (run.selected_classes && run.selected_classes.length > 0) {
        classContainer.innerHTML = run.selected_classes.map(c =>
            `<span class="px-2 py-0.5 text-xs rounded bg-gray-800 border border-gray-700 text-gray-300">${c}</span>`
        ).join("");
    } else {
        classContainer.innerHTML = "";
    }
}

function managePolling(run) {
    const active = run.status === "pending" || run.status === "running";
    document.getElementById("pollingSpinner").classList.toggle("hidden", !active);

    if (active && !pollTimer) {
        pollTimer = setInterval(loadRun, 5000);
    } else if (!active && pollTimer) {
        clearInterval(pollTimer);
        pollTimer = null;
    }
}

// --- Tab management ---

function switchTab(name) {
    if (activeTab === "test" && name !== "test") stopCamera();
    activeTab = name;

    document.querySelectorAll(".tab-btn").forEach(btn => {
        const isActive = btn.id === `tab-${name}`;
        btn.className = `tab-btn px-4 py-2 text-sm rounded-t-lg transition-colors ${
            isActive
                ? "bg-gray-900 border border-gray-800 border-b-gray-900 text-white font-medium"
                : "text-gray-500 hover:text-gray-300"
        }`;
    });

    document.querySelectorAll(".tab-panel").forEach(panel => {
        panel.classList.toggle("hidden", panel.id !== `panel-${name}`);
    });

    loadTabData(name);
}

function loadTabData(name) {
    if (_loaded.has(name)) return;
    _loaded.add(name);

    if (name === "status")  renderStatusPanel(runData);
    if (name === "test")    initTestPanel(runData);
    if (name === "matrix")  loadConfusionMatrix();
    if (name === "metrics") loadPerClassMetrics();
}

// --- Status tab ---

function renderStatusPanel(run) {
    if (!run) return;

    const states = { pending: "statusPending", running: "statusRunning", failed: "statusFailed", done: "statusDone" };
    Object.values(states).forEach(id => document.getElementById(id).classList.add("hidden"));
    document.getElementById(states[run.status] || "statusFailed").classList.remove("hidden");

    if (run.status === "done") {
        document.getElementById("metricAccuracy").textContent = run.accuracy != null ? (run.accuracy * 100).toFixed(1) + "%" : "—";
        document.getElementById("metricLoss").textContent     = run.loss      != null ? run.loss.toFixed(4)              : "—";
        document.getElementById("metricEpochs").textContent   = run.epochs_run ?? "—";

        const ts = `?t=${Date.now()}`;
        document.getElementById("chartAccuracy").src = `/admin/training/runs/${RUN_ID}/artifact/grafica_precision.png${ts}`;
        document.getElementById("chartLoss").src     = `/admin/training/runs/${RUN_ID}/artifact/grafica_perdida.png${ts}`;
    }
}

// --- Test tab ---

function initTestPanel(run) {
    if (!run) return;
    const ready = run.status === "done";
    document.getElementById("testNotReady").classList.toggle("hidden", ready);
    document.getElementById("testReady").classList.toggle("hidden", !ready);
}

async function runInference() {
    const input = document.getElementById("testFileInput");
    if (!input.files || input.files.length === 0) {
        showToast("Select an image first", "warn");
        return;
    }

    const file = input.files[0];
    const btn  = document.getElementById("inferBtn");
    btn.disabled    = true;
    btn.textContent = "Running…";

    const imageDataUrl = await new Promise(resolve => {
        const reader = new FileReader();
        reader.onload = e => resolve(e.target.result);
        reader.readAsDataURL(file);
    });

    const formData = new FormData();
    formData.append("file", file);

    try {
        const res  = await fetch(`/admin/training/runs/${RUN_ID}/predict`, {
            method: "POST", credentials: "include", body: formData,
        });
        const data = await res.json();
        if (!res.ok) { showToast(data.detail || "Inference failed", "error"); return; }
        renderInferenceResult(data, imageDataUrl);
    } finally {
        btn.disabled    = false;
        btn.textContent = "Run Inference";
    }
}

function renderInferenceResult(data, imageDataUrl) {
    document.getElementById("inferResult").classList.remove("hidden");

    const imgEl = document.getElementById("inferImage");
    if (imageDataUrl) {
        imgEl.src = imageDataUrl;
        imgEl.classList.remove("hidden");
    } else {
        imgEl.classList.add("hidden");
    }

    document.getElementById("inferClass").textContent = data.predicted_class;

    document.getElementById("inferScores").innerHTML = data.all_scores.map(s => {
        const isTop    = s.class === data.predicted_class;
        const barColor = isTop ? "bg-green-500" : "bg-blue-500";
        const label    = isTop ? "text-white font-medium" : "text-gray-400";
        const conf     = isTop ? "text-green-400 font-medium" : "text-gray-500";
        return `<div class="flex items-center gap-3">
            <span class="text-sm ${label} w-28 truncate" title="${s.class}">${s.class}</span>
            <div class="flex-1 bg-gray-800 rounded-full h-1.5 overflow-hidden">
                <div class="${barColor} h-1.5 rounded-full" style="width:${s.confidence}%"></div>
            </div>
            <span class="text-sm ${conf} w-12 text-right">${s.confidence.toFixed(1)}%</span>
        </div>`;
    }).join("");
}

// --- Test mode toggle ---

function setTestMode(mode) {
    const isCamera = mode === "camera";
    document.getElementById("testUploadPanel").classList.toggle("hidden", isCamera);
    document.getElementById("testCameraPanel").classList.toggle("hidden", !isCamera);
    document.getElementById("inferResult").classList.add("hidden");

    const active   = "px-4 py-1.5 text-sm rounded-lg transition-colors bg-purple-600/20 text-purple-400 border border-purple-600/30 font-medium";
    const inactive = "px-4 py-1.5 text-sm rounded-lg transition-colors text-gray-500 hover:text-gray-300 border border-transparent";
    document.getElementById("testModeUpload").className = isCamera ? inactive : active;
    document.getElementById("testModeCamera").className = isCamera ? active   : inactive;

    if (!isCamera) stopCamera();
}

// --- Camera ---

async function toggleCamera() {
    if (cameraStream) {
        stopCamera();
    } else {
        await startCamera();
    }
}

async function startCamera() {
    const errorEl = document.getElementById("cameraError");
    errorEl.classList.add("hidden");

    try {
        cameraStream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } });
        const video = document.getElementById("cameraFeed");
        video.srcObject = cameraStream;
        document.getElementById("cameraPlaceholder").classList.add("hidden");
        document.getElementById("captureBtn").disabled = false;
        document.getElementById("startCameraBtn").textContent = "Stop Camera";
    } catch (err) {
        cameraStream = null;
        errorEl.textContent = err.name === "NotAllowedError"
            ? "Camera permission denied. Allow camera access and try again."
            : "Could not access camera: " + err.message;
        errorEl.classList.remove("hidden");
    }
}

function stopCamera() {
    if (!cameraStream) return;
    cameraStream.getTracks().forEach(t => t.stop());
    cameraStream = null;

    const video = document.getElementById("cameraFeed");
    if (video) video.srcObject = null;

    const placeholder = document.getElementById("cameraPlaceholder");
    if (placeholder) placeholder.classList.remove("hidden");

    const captureBtn = document.getElementById("captureBtn");
    if (captureBtn) captureBtn.disabled = true;

    const startBtn = document.getElementById("startCameraBtn");
    if (startBtn) startBtn.textContent = "Start Camera";
}

async function captureAndTest() {
    if (!cameraStream) return;

    const video  = document.getElementById("cameraFeed");
    const canvas = document.getElementById("cameraCanvas");
    canvas.width  = video.videoWidth;
    canvas.height = video.videoHeight;
    canvas.getContext("2d").drawImage(video, 0, 0);

    const captureBtn = document.getElementById("captureBtn");
    captureBtn.disabled    = true;
    captureBtn.textContent = "Running…";

    const imageDataUrl = canvas.toDataURL("image/jpeg", 0.92);

    canvas.toBlob(async (blob) => {
        try {
            const formData = new FormData();
            formData.append("file", blob, "capture.jpg");

            const res  = await fetch(`/admin/training/runs/${RUN_ID}/predict`, {
                method: "POST", credentials: "include", body: formData,
            });
            const data = await res.json();
            if (!res.ok) { showToast(data.detail || "Inference failed", "error"); return; }
            renderInferenceResult(data, imageDataUrl);
        } finally {
            captureBtn.disabled    = false;
            captureBtn.textContent = "Capture & Test";
        }
    }, "image/jpeg", 0.92);
}

window.addEventListener("beforeunload", stopCamera);

// --- Confusion Matrix tab ---

async function loadConfusionMatrix() {
    document.getElementById("matrixLoading").classList.remove("hidden");
    document.getElementById("matrixUnavailable").classList.add("hidden");
    document.getElementById("matrixContent").classList.add("hidden");

    const res  = await fetch(`/admin/training/runs/${RUN_ID}/confusion-matrix`, { credentials: "include" });
    const data = await res.json();

    document.getElementById("matrixLoading").classList.add("hidden");

    if (!data.available) {
        document.getElementById("matrixUnavailable").classList.remove("hidden");
        return;
    }

    renderConfusionMatrix(data.data);
    document.getElementById("matrixContent").classList.remove("hidden");
}

function renderConfusionMatrix(data) {
    const { class_names, matrix } = data;
    const n = class_names.length;

    // Find max value for relative intensity (excluding diagonal optionally)
    const maxVal = Math.max(...matrix.flat().filter(v => v > 0), 1);

    let html = `<table class="border-collapse text-xs">
        <thead><tr>
            <th class="px-2 py-1 text-gray-500 text-right">Actual \\ Predicted</th>`;
    for (const cls of class_names) {
        html += `<th class="px-3 py-2 text-gray-400 font-medium whitespace-nowrap">${cls}</th>`;
    }
    html += `</tr></thead><tbody>`;

    for (let i = 0; i < n; i++) {
        html += `<tr><td class="px-2 py-2 text-gray-400 font-medium text-right whitespace-nowrap">${class_names[i]}</td>`;
        for (let j = 0; j < n; j++) {
            const val = matrix[i][j];
            const isDiag = i === j;
            let cellClass = "px-3 py-2 text-center border border-gray-800 min-w-[48px]";
            let style = "";

            if (isDiag && val > 0) {
                const intensity = Math.round(40 + (val / maxVal) * 60);
                style = `background-color: rgba(34,197,94,${(intensity / 100).toFixed(2)}); color: white;`;
            } else if (!isDiag && val > 0) {
                const intensity = Math.round(20 + (val / maxVal) * 50);
                style = `background-color: rgba(239,68,68,${(intensity / 100).toFixed(2)}); color: white;`;
            } else {
                style = "background-color: rgba(31,41,55,0.5); color: rgb(107,114,128);";
            }

            html += `<td class="${cellClass}" style="${style}">${val}</td>`;
        }
        html += `</tr>`;
    }

    html += `</tbody></table>`;
    document.getElementById("matrixTable").innerHTML = html;
}

// --- Precision View tab ---

async function loadPerClassMetrics() {
    document.getElementById("metricsLoading").classList.remove("hidden");
    document.getElementById("metricsUnavailable").classList.add("hidden");
    document.getElementById("metricsContent").classList.add("hidden");

    const res  = await fetch(`/admin/training/runs/${RUN_ID}/per-class-metrics`, { credentials: "include" });
    const data = await res.json();

    document.getElementById("metricsLoading").classList.add("hidden");

    if (!data.available) {
        document.getElementById("metricsUnavailable").classList.remove("hidden");
        return;
    }

    renderPerClassMetrics(data.data);
    document.getElementById("metricsContent").classList.remove("hidden");
}

function renderPerClassMetrics(data) {
    const skipKeys = new Set(["accuracy", "macro avg", "weighted avg"]);
    const classes  = Object.entries(data).filter(([k]) => !skipKeys.has(k));

    const summaryKeys = ["macro avg", "weighted avg"].filter(k => data[k]);

    const pct = v => (v * 100).toFixed(1) + "%";
    const row = (label, entry, isHeader = false) => `
        <tr class="border-t border-gray-800 ${isHeader ? "bg-gray-800/40" : "hover:bg-gray-800/20"}">
            <td class="px-4 py-3 ${isHeader ? "text-gray-400 italic" : "text-gray-200"}">${label}</td>
            <td class="px-4 py-3 text-gray-300">${pct(entry.precision)}</td>
            <td class="px-4 py-3 text-gray-300">${pct(entry.recall)}</td>
            <td class="px-4 py-3 text-gray-300">${pct(entry["f1-score"])}</td>
            <td class="px-4 py-3 text-gray-400">${entry.support}</td>
        </tr>`;

    let html = classes.map(([k, v]) => row(k, v)).join("");

    if (summaryKeys.length) {
        html += `<tr class="border-t-2 border-gray-700"><td colspan="5"></td></tr>`;
        html += summaryKeys.map(k => row(k, data[k], true)).join("");
    }

    if (data.accuracy != null) {
        html += `
        <tr class="border-t border-gray-800 bg-gray-800/40">
            <td class="px-4 py-3 text-gray-400 italic" colspan="3">Overall Accuracy</td>
            <td class="px-4 py-3 text-green-400 font-semibold" colspan="2">${pct(data.accuracy)}</td>
        </tr>`;
    }

    document.getElementById("metricsBody").innerHTML = html;
}

// --- Shared utilities ---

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
