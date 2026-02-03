// ------------------------------------------------------------
// ELEMENT HOOKS
// ------------------------------------------------------------
const statusPill = document.getElementById("status-pill");
const statusDetail = document.getElementById("status-detail");
const activityFeed = document.getElementById("activity-feed");
const botResponses = document.getElementById("bot-responses");
const snapshotLog = document.getElementById("snapshot-log");
const commandInput = document.getElementById("commandInput");
const commandSend = document.getElementById("commandSend");

// ------------------------------------------------------------
// HELPERS
// ------------------------------------------------------------
function appendItem(container, text, cls = "") {
    if (!container) return;
    const div = document.createElement("div");
    if (cls) div.className = cls;
    div.textContent = text;
    container.appendChild(div);
    container.scrollTop = container.scrollHeight;
}

function setConnected(connected) {
    if (!statusPill || !statusDetail) return;
    if (connected) {
        statusPill.classList.remove("status-disconnected");
        statusPill.classList.add("status-connected");
        statusPill.textContent = "Connected";
        statusDetail.textContent = "Linked to engine.";
    } else {
        statusPill.classList.remove("status-connected");
        statusPill.classList.add("status-disconnected");
        statusPill.textContent = "Disconnected";
        statusDetail.textContent = "Waiting for backend…";
    }
}

// ------------------------------------------------------------
// WEBSOCKET
// ------------------------------------------------------------
const socket = new WebSocket("ws://localhost:8000");

socket.onopen = () => {
    setConnected(true);
    appendItem(activityFeed, "HUD connected to engine.", "activity-item");
};

socket.onclose = () => {
    setConnected(false);
    appendItem(activityFeed, "HUD disconnected from engine.", "activity-item");
};

socket.onerror = () => {
    setConnected(false);
    appendItem(activityFeed, "HUD WebSocket error.", "activity-item");
};

socket.onmessage = (event) => {
    let msg;
    try {
        msg = JSON.parse(event.data);
    } catch {
        appendItem(activityFeed, "Received non‑JSON message.", "activity-item");
        return;
    }

    const t = msg.type;

    // -----------------------------
    // BROADCAST EVENTS
    // -----------------------------
    if (t === "broadcast") {
        const source = msg.source || "unknown";
        const ev = msg.event || "event";
        const payload = msg.payload || {};
        appendItem(
            activityFeed,
            `[${source}] ${ev}: ${JSON.stringify(payload)}`,
            "activity-item"
        );
        return;
    }

    // -----------------------------
    // SNAPSHOTS
    // -----------------------------
    if (t === "snapshot") {
        const payload = msg.payload || {};
        appendItem(snapshotLog, JSON.stringify(payload), "snapshot-item");
        return;
    }

    // -----------------------------
    // BOT RESPONSES
    // -----------------------------
    if (t === "response") {
        const bot = msg.bot_name || "unknown";
        const status = msg.status || "unknown";
        const rawResult = msg.result;

        const payload =
            rawResult && rawResult.result && rawResult.result.plan
                ? rawResult.result
                : rawResult && rawResult.plan
                    ? rawResult
                    : rawResult;

        appendItem(
            botResponses,
            `[${bot}] ${status}: ${JSON.stringify(payload)}`,
            "bot-response-item"
        );
        return;
    }

    // -----------------------------
    // OTHER TYPES
    // -----------------------------
    appendItem(
        activityFeed,
        `Unknown message type: ${t} → ${JSON.stringify(msg)}`,
        "activity-item"
    );
};

// ------------------------------------------------------------
// COMMAND BAR → SEND TO COMMANDER
// ------------------------------------------------------------
function sendCommand() {
    if (!commandInput) return;
    const text = commandInput.value.trim();
    if (!text) return;

    if (socket.readyState !== WebSocket.OPEN) {
        appendItem(activityFeed, "Cannot send command: socket not open.", "activity-item");
        return;
    }

    const task = {
        type: "task",
        agent: "commander",
        role: "commander",
        action: "interpret",
        args: { text },
        task_id: (crypto && crypto.randomUUID) ? crypto.randomUUID() : String(Date.now()),
        protocol_version: "1.0"
    };

    socket.send(JSON.stringify(task));
    appendItem(activityFeed, `COMMAND › ${text}`, "activity-item");
    commandInput.value = "";
}

if (commandSend) {
    commandSend.addEventListener("click", sendCommand);
}
if (commandInput) {
    commandInput.addEventListener("keydown", (e) => {
        if (e.key === "Enter") sendCommand();
    });
}
