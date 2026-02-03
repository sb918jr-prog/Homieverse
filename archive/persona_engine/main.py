import json
import time
from pathlib import Path

BOT_NAME = "persona_engine"


# ---------------------------------------------------------
# STORAGE
# ---------------------------------------------------------

def _persona_root():
    base = Path(".").resolve()
    root = base / "persona_store"
    root.mkdir(parents=True, exist_ok=True)
    return root

def _persona_file():
    return _persona_root() / "personas.json"

def _load_personas():
    path = _persona_file()
    if not path.exists():
        return {"active": "default", "profiles": {}}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except:
        return {"active": "default", "profiles": {}}

def _save_personas(data):
    path = _persona_file()
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


# ---------------------------------------------------------
# DEFAULT PERSONA PROFILES
# ---------------------------------------------------------

DEFAULT_PROFILES = {
    "default": {
        "tone": "neutral",
        "style": "balanced",
        "constraints": [],
        "boosts": []
    },
    "tactical": {
        "tone": "precise",
        "style": "minimal",
        "constraints": ["no_fluff", "high_clarity"],
        "boosts": ["logic", "efficiency"]
    },
    "mythic": {
        "tone": "epic",
        "style": "symbolic",
        "constraints": ["high_context"],
        "boosts": ["narrative", "metaphor"]
    },
    "homie": {
        "tone": "casual",
        "style": "friendly",
        "constraints": ["no_formality"],
        "boosts": ["relatability", "warmth"]
    },
    "analyst": {
        "tone": "technical",
        "style": "structured",
        "constraints": ["rigor"],
        "boosts": ["logic", "analysis"]
    },
    "creator": {
        "tone": "imaginative",
        "style": "expansive",
        "constraints": [],
        "boosts": ["creativity", "divergence"]
    },
    "sage": {
        "tone": "calm",
        "style": "reflective",
        "constraints": ["slow_thinking"],
        "boosts": ["wisdom", "depth"]
    }
}


# ---------------------------------------------------------
# PERSONA ENGINE
# ---------------------------------------------------------

def set_persona(name: str):
    data = _load_personas()

    if name not in data["profiles"] and name not in DEFAULT_PROFILES:
        return False

    data["active"] = name
    _save_personas(data)
    return True


def get_active_persona():
    data = _load_personas()
    name = data["active"]

    if name in data["profiles"]:
        return data["profiles"][name]

    return DEFAULT_PROFILES.get(name, DEFAULT_PROFILES["default"])


def add_custom_persona(name: str, profile: dict):
    data = _load_personas()
    data["profiles"][name] = profile
    _save_personas(data)
    return True


def apply_persona_to_task(task: dict) -> dict:
    """
    Inject persona metadata into a task so downstream bots
    can adjust reasoning style.
    """
    persona = get_active_persona()

    task["meta"] = task.get("meta", {})
    task["meta"]["persona"] = persona

    return task


# ---------------------------------------------------------
# AUTONOMY v3 API
# ---------------------------------------------------------

def handle_request(request: dict) -> dict:
    action = request.get("action")

    if action == "set_persona":
        ok = set_persona(request.get("name"))
        return {"success": ok}

    if action == "get_persona":
        return {"persona": get_active_persona()}

    if action == "add_persona":
        ok = add_custom_persona(request.get("name"), request.get("profile", {}))
        return {"success": ok}

    if action == "apply":
        task = request.get("task", {})
        return {"task": apply_persona_to_task(task)}

    return {"error": "unknown_action"}
