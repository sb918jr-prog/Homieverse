
# ------------------------------------------------------------
# PROTOCOL VALIDATOR (Strict, Browser‑Free, Final Form)
# ------------------------------------------------------------

PROTOCOL_VERSION = "1.0"

REQUIRED_FIELDS = {
    "task": ["type", "agent", "action", "args", "task_id"],
    "response": ["type", "bot_name", "status", "task_id"],
    "snapshot": ["type", "payload"],
}

ALLOWED_TYPES = set(REQUIRED_FIELDS.keys())

ALLOWED_AGENTS = {
    "api",
    "architect",
    "automation",
    "autonomy",
    "builder",
    "commander",
    "debugger",
    "deployment",
    "engineer",
    "evaluator",
    "forecaster",
    "guardian",
    "historian",
    "librarian",
    "memory",
    "negotiator",
    "planner",
    "security",
    "simulation",
    "strategist",
    "synthesizer",
    "ui",
}

ALLOWED_STATUS = {"success", "failed"}


def validate_message(msg: dict) -> bool:
    """
    Strict protocol validator.
    Ensures message type, required fields, and structural correctness.
    No browser_context, no legacy fields, no ambiguity.
    """

    if not isinstance(msg, dict):
        return False

    msg_type = msg.get("type")
    if msg_type not in ALLOWED_TYPES:
        return False

    # Required fields for this message type
    for field in REQUIRED_FIELDS[msg_type]:
        if field not in msg:
            return False

    # -------------------------
    # TASK VALIDATION
    # -------------------------
    if msg_type == "task":
        if msg.get("agent") not in ALLOWED_AGENTS:
            return False

        if not isinstance(msg.get("action"), str) or not msg["action"]:
            return False

        if not isinstance(msg.get("args"), dict):
            return False

        if not isinstance(msg.get("task_id"), str):
            return False

        return True

    # -------------------------
    # RESPONSE VALIDATION
    # -------------------------
    if msg_type == "response":
        if not isinstance(msg.get("bot_name"), str):
            return False

        if msg.get("status") not in ALLOWED_STATUS:
            return False

        if not isinstance(msg.get("task_id"), str):
            return False

        return True

    # -------------------------
    # SNAPSHOT VALIDATION
    # -------------------------
    if msg_type == "snapshot":
        payload = msg.get("payload")
        if not isinstance(payload, dict):
            return False

        return True

    return False
