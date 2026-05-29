// --- State ---
let selectedRunId  = null;
let cameraStream   = null;
let activeMode     = "upload";

// --- Init ---
document.addEventListener("DOMContentLoaded", loadModels);

// --- Step 1: Model list ---

async function loadModels() {
    const res = await fetch("/models", { credentials: "include" });
    if (!res.ok) { showToast("Failed to load models", "error"); return; }
    const data = await res.json();

    document.getElementById("modelsLoading").classList.add("hidden");

    if (!data.items.length) {
        document.getElementById("modelsEmpty").classList.remove("hidden");
        return;
    }

    const grid = document.getElementById("modelsGrid");
    grid.classList.remove("hidden");
    grid.innerHTML = data.items.map(run => modelCard(run)).join("");
}

function modelCard(run) {
    const acc     = run.accuracy != null ? (run.accuracy * 100).toFixed(1) + "%" : "—";
    const loss    = run.loss     != null ? run.loss.toFixed(4)                    : "—";
    const epochs  = run.epochs_run ?? "—";
    const date    = run.finished_at ? new Date(run.finished_at).toLocaleDateString() : "—";
    const classes = (run.selected_classes || [])
        .map(c => `<span class="px-2 py-0.5 text-xs rounded bg-gray-800 border border-gray-700 text-gray-300">${c}</span>`)
        .join(" ");

    return `
    <div class="bg-gray-900 rounded-xl border border-gray-800 p-5 flex flex-col gap-4">
        <div class="flex items-center justify-between">
            <span class="font-semibold text-sm">Run #${run.id}</span>
            <span class="text-xs text-gray-500">${date}</span>
        </div>
        <div class="grid grid-cols-3 gap-2 text-center">
            <div class="bg-gray-800/60 rounded-lg py-2">
                <p class="text-xs text-gray-500 mb-0.5">Accuracy</p>
                <p class="text-sm font-bold text-green-400">${acc}</p>
            </div>
            <div class="bg-gray-800/60 rounded-lg py-2">
                <p class="text-xs text-gray-500 mb-0.5">Loss</p>
                <p class="text-sm font-bold text-yellow-400">${loss}</p>
            </div>
            <div class="bg-gray-800/60 rounded-lg py-2">
                <p class="text-xs text-gray-500 mb-0.5">Epochs</p>
                <p class="text-sm font-bold text-blue-400">${epochs}</p>
            </div>
        </div>
        <div class="flex flex-wrap gap-1">${classes}</div>
        <button onclick='selectModel(${JSON.stringify(run)})'
            class="w-full bg-blue-600 hover:bg-blue-700 rounded-lg py-2 text-sm font-medium transition-colors">
            Use this model →
        </button>
    </div>`;
}

// --- Step 2: Inference panel ---

function selectModel(run) {
    selectedRunId = run.id;

    document.getElementById("inferTitle").textContent   = `Run #${run.id}`;
    const acc = run.accuracy != null ? ` · ${(run.accuracy * 100).toFixed(1)}% accuracy` : "";
    document.getElementById("inferSubtitle").textContent =
        (run.selected_classes || []).join(", ") + acc;

    document.getElementById("stepModels").classList.add("hidden");
    document.getElementById("stepInfer").classList.remove("hidden");

    // Reset inference UI
    document.getElementById("inferResult").classList.add("hidden");
    document.getElementById("filePreview").classList.add("hidden");
    document.getElementById("fileInput").value = "";
    setMode("upload");
}

function backToModels() {
    stopCamera();
    selectedRunId = null;
    document.getElementById("stepInfer").classList.add("hidden");
    document.getElementById("stepModels").classList.remove("hidden");
}

// --- Mode toggle ---

function setMode(mode) {
    activeMode = mode;
    const isCamera = mode === "camera";

    document.getElementById("uploadPanel").classList.toggle("hidden", isCamera);
    document.getElementById("cameraPanel").classList.toggle("hidden", !isCamera);
    document.getElementById("inferResult").classList.add("hidden");

    const active   = "px-4 py-1.5 text-sm rounded-lg transition-colors bg-blue-600/20 text-blue-400 border border-blue-600/30 font-medium";
    const inactive = "px-4 py-1.5 text-sm rounded-lg transition-colors text-gray-500 hover:text-gray-300 border border-transparent";
    document.getElementById("modeUploadBtn").className = isCamera ? inactive : active;
    document.getElementById("modeCameraBtn").className = isCamera ? active   : inactive;

    if (!isCamera) stopCamera();
}

// --- Upload inference ---

function onFileSelected(input) {
    const file = input.files[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = e => {
        document.getElementById("previewImg").src = e.target.result;
        document.getElementById("filePreview").classList.remove("hidden");
        document.getElementById("inferResult").classList.add("hidden");
    };
    reader.readAsDataURL(file);
}

async function runUploadInference() {
    const input = document.getElementById("fileInput");
    if (!input.files || !input.files[0]) { showToast("Select an image first", "warn"); return; }

    const file = input.files[0];
    const btn  = document.getElementById("runBtn");
    btn.disabled    = true;
    btn.textContent = "Running…";

    const imageDataUrl = await readAsDataURL(file);
    const formData     = new FormData();
    formData.append("file", file);

    try {
        const res  = await fetch(`/models/${selectedRunId}/predict`, {
            method: "POST", credentials: "include", body: formData,
        });
        const data = await res.json();
        if (!res.ok) { showToast(data.detail || "Prediction failed", "error"); return; }
        renderResult(data, imageDataUrl);
    } finally {
        btn.disabled    = false;
        btn.textContent = "Run Prediction";
    }
}

// --- Camera ---

async function toggleCamera() {
    cameraStream ? stopCamera() : await startCamera();
}

async function startCamera() {
    const errorEl = document.getElementById("cameraError");
    errorEl.classList.add("hidden");
    try {
        cameraStream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } });
        const video  = document.getElementById("cameraFeed");
        video.srcObject = cameraStream;
        document.getElementById("cameraPlaceholder").classList.add("hidden");
        document.getElementById("captureBtn").disabled         = false;
        document.getElementById("startCameraBtn").textContent  = "Stop Camera";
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

    const ph = document.getElementById("cameraPlaceholder");
    if (ph) ph.classList.remove("hidden");

    const cap = document.getElementById("captureBtn");
    if (cap) cap.disabled = true;

    const btn = document.getElementById("startCameraBtn");
    if (btn) btn.textContent = "Start Camera";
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
            const res  = await fetch(`/models/${selectedRunId}/predict`, {
                method: "POST", credentials: "include", body: formData,
            });
            const data = await res.json();
            if (!res.ok) { showToast(data.detail || "Inference failed", "error"); return; }
            renderResult(data, imageDataUrl);
        } finally {
            captureBtn.disabled    = false;
            captureBtn.textContent = "Capture & Test";
        }
    }, "image/jpeg", 0.92);
}

window.addEventListener("beforeunload", stopCamera);

// --- Result rendering ---

function renderResult(data, imageDataUrl) {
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

// --- Utilities ---

function readAsDataURL(file) {
    return new Promise(resolve => {
        const r = new FileReader();
        r.onload = e => resolve(e.target.result);
        r.readAsDataURL(file);
    });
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
