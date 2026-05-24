let sessionId = null;

const statusEl = document.getElementById("status");
const chatSection = document.getElementById("chat-section");
const messagesEl = document.getElementById("messages");

// ── Tab Switching ──────────────────────────────────────────

function switchTab(tab) {
    document.querySelectorAll(".tab").forEach(t => t.classList.remove("active"));
    document.getElementById("youtube-tab").classList.add("hidden");
    document.getElementById("file-tab").classList.add("hidden");

    if (tab === "youtube") {
        document.getElementById("youtube-tab").classList.remove("hidden");
        document.querySelectorAll(".tab")[0].classList.add("active");
    } else {
        document.getElementById("file-tab").classList.remove("hidden");
        document.querySelectorAll(".tab")[1].classList.add("active");
    }
}

// ── Process YouTube Video ──────────────────────────────────

async function processVideo() {
    const url = document.getElementById("video-url").value.trim();
    if (!url) {
        setStatus("Please enter a YouTube URL.", "error");
        return;
    }

    const btn = document.getElementById("process-video-btn");
    btn.disabled = true;
    btn.textContent = "Processing...";
    setStatus("Fetching transcript and building index...", "loading");
    resetChat();

    try {
        const res = await fetch("/api/process-video", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ url }),
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Failed to process video");

        sessionId = data.session_id;
        setStatus(`Ready! Processed ${data.chunks_count} chunks.`, "success");
        chatSection.classList.remove("hidden");
        document.getElementById("question").focus();
    } catch (err) {
        setStatus(err.message, "error");
    } finally {
        btn.disabled = false;
        btn.textContent = "Process";
    }
}

// ── Process File Upload ────────────────────────────────────

async function processFile() {
    const fileInput = document.getElementById("file-input");
    const file = fileInput.files[0];
    if (!file) {
        setStatus("Please select a file.", "error");
        return;
    }

    const btn = document.getElementById("process-file-btn");
    btn.disabled = true;
    btn.textContent = "Uploading...";
    setStatus(`Processing ${file.name}...`, "loading");
    resetChat();

    const formData = new FormData();
    formData.append("file", file);

    try {
        const res = await fetch("/api/process-file", {
            method: "POST",
            body: formData,
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Failed to process file");

        sessionId = data.session_id;
        setStatus(`Ready! Processed ${data.chunks_count} chunks from ${file.name}.`, "success");
        chatSection.classList.remove("hidden");
        document.getElementById("question").focus();
    } catch (err) {
        setStatus(err.message, "error");
    } finally {
        btn.disabled = false;
        btn.textContent = "Upload";
    }
}

// ── Send Chat Message ──────────────────────────────────────

async function sendMessage() {
    const input = document.getElementById("question");
    const question = input.value.trim();
    if (!question || !sessionId) return;

    input.value = "";
    document.getElementById("send-btn").disabled = true;

    addMessage(question, "user");
    const loadingEl = addMessage("Thinking...", "bot loading");

    try {
        const res = await fetch("/api/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ session_id: sessionId, question }),
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Failed to get answer");

        loadingEl.textContent = data.answer;
        loadingEl.classList.remove("loading");
    } catch (err) {
        loadingEl.textContent = "Error: " + err.message;
        loadingEl.classList.remove("loading");
    } finally {
        document.getElementById("send-btn").disabled = false;
        input.focus();
    }
}

// ── Helpers ────────────────────────────────────────────────

function addMessage(text, className) {
    const div = document.createElement("div");
    div.className = "message " + className;
    div.textContent = text;
    messagesEl.appendChild(div);
    messagesEl.scrollTop = messagesEl.scrollHeight;
    return div;
}

function setStatus(text, type) {
    statusEl.textContent = text;
    statusEl.className = "status " + (type || "");
}

function resetChat() {
    sessionId = null;
    chatSection.classList.add("hidden");
    messagesEl.innerHTML = "";
}
