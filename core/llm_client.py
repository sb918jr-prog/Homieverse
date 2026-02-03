# F:\HomieverseAI\JarvisProject\core\llm_client.py

import os
import json
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests

# ------------------------------------------------------------
# PATHS & CONSTANTS
# ------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parents[1]
KNOWLEDGE_DIR = PROJECT_ROOT / "knowledge"

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434/api/chat")
DEFAULT_MODEL = os.getenv("DEFAULT_LLM_MODEL", "llama3.1:latest")

# Optional: use your existing model router if present
try:
    from core.model_router import get_model_for_role as _router_get_model_for_role
except Exception:
    _router_get_model_for_role = None


# ------------------------------------------------------------
# KNOWLEDGE PACK LOADING
# ------------------------------------------------------------
def _read_file(path: Path) -> Optional[str]:
    try:
        if path.is_file():
            return path.read_text(encoding="utf-8")
    except Exception:
        pass
    return None


def load_knowledge_pack(role: str) -> str:
    """
    Load role-specific and global Knowledge Packs from /knowledge.
    - {role}.md
    - global.md (optional)
    Returns a single concatenated string (or "" if none).
    """
    role = (role or "").strip().lower()
    parts: List[str] = []

    # Role-specific pack
    role_file = KNOWLEDGE_DIR / f"{role}.md"
    txt = _read_file(role_file)
    if txt:
        parts.append(f"# Role: {role}\n\n" + txt.strip())

    # Global pack
    global_file = KNOWLEDGE_DIR / "global.md"
    gtxt = _read_file(global_file)
    if gtxt:
        parts.append("# Global Knowledge\n\n" + gtxt.strip())

    return "\n\n---\n\n".join(parts) if parts else ""


def _build_system_prompt(role: str) -> str:
    """
    Base system prompt + injected Knowledge Pack.
    """
    base = [
        "You are a deterministic, tool-aware assistant inside HomieverseOS.",
        "You must be concise, accurate, and avoid hallucinations.",
        "Never invent data that is not present in the provided context.",
        "If something is unknown, explicitly say it is unknown.",
    ]
    kp = load_knowledge_pack(role)
    if kp:
        base.append("\n[KNOWLEDGE PACK]\n" + kp)
    return "\n".join(base)


# ------------------------------------------------------------
# MODEL ROUTING
# ------------------------------------------------------------
def get_model_for_role(role: str) -> str:
    """
    Use core.model_router if available; otherwise fall back to DEFAULT_MODEL.
    """
    if _router_get_model_for_role is not None:
        try:
            model = _router_get_model_for_role(role)
            if isinstance(model, str) and model.strip():
                return model
        except Exception:
            pass
    return DEFAULT_MODEL


# ------------------------------------------------------------
# OLLAMA CHAT CALL
# ------------------------------------------------------------
def _call_ollama_chat(
    model: str,
    messages: List[Dict[str, Any]],
    *,
    temperature: float = 0.2,
    max_retries: int = 2,
    timeout: float = 60.0,
    json_mode: bool = False,
) -> Dict[str, Any]:
    """
    Low-level Ollama /api/chat wrapper.
    Returns:
      {
        "status": "ok" | "error",
        "raw": <raw_text_or_error>,
        "model": <model_name>,
      }
    """
    payload = {
        "model": model,
        "messages": messages,
        "stream": False,
        "options": {
            "temperature": float(temperature),
        },
    }

    attempt = 0
    last_error: Optional[str] = None

    while attempt <= max_retries:
        attempt += 1
        try:
            resp = requests.post(
                OLLAMA_URL,
                json=payload,
                timeout=timeout,
            )
            if resp.status_code != 200:
                last_error = f"HTTP {resp.status_code}: {resp.text[:500]}"
                continue

            data = resp.json()
            msg = data.get("message", {}) if isinstance(data, dict) else {}
            content = msg.get("content", "")
            if not isinstance(content, str):
                content = str(content)

            return {
                "status": "ok",
                "raw": content,
                "model": model,
            }
        except Exception as exc:
            last_error = str(exc)
            time.sleep(0.5)

    return {
        "status": "error",
        "raw": last_error or "Unknown error calling Ollama.",
        "model": model,
    }


# ------------------------------------------------------------
# PUBLIC ENTRYPOINT: call_llm
# ------------------------------------------------------------
def call_llm(
    role: str,
    messages: List[Dict[str, str]],
    *,
    model: Optional[str] = None,
    temperature: float = 0.2,
    json_mode: bool = False,
) -> Dict[str, Any]:
    """
    High-level LLM entrypoint for bots.

    Args:
      role: logical role ("synthesizer", "engineer", etc.).
      messages: list of {"role": "system"|"user"|"assistant", "content": "..."}.
      model: optional explicit model override.
      temperature: float, default 0.2.
      json_mode: if True, attempt to parse response as JSON.

    Returns:
      For json_mode=False:
        {"status": "ok"|"error", "text": <str>, "raw": <str>, "model": <str>}
      For json_mode=True:
        {"status": "ok"|"error", "json": <obj_or_None>, "raw": <str>, "model": <str>}
    """
    role = (role or "").strip().lower()
    sys_prompt = _build_system_prompt(role)

    full_messages: List[Dict[str, str]] = []
    if sys_prompt:
        full_messages.append({"role": "system", "content": sys_prompt})
    full_messages.extend(messages or [])

    model_name = model or get_model_for_role(role)
    base_resp = _call_ollama_chat(
        model=model_name,
        messages=full_messages,
        temperature=temperature,
        json_mode=json_mode,
    )

    if base_resp["status"] != "ok":
        if json_mode:
            return {
                "status": "error",
                "json": None,
                "raw": base_resp.get("raw", ""),
                "model": base_resp.get("model"),
            }
        return {
            "status": "error",
            "text": "",
            "raw": base_resp.get("raw", ""),
            "model": base_resp.get("model"),
        }

    raw = base_resp["raw"]

    if json_mode:
        try:
            parsed = json.loads(raw)
            return {
                "status": "ok",
                "json": parsed,
                "raw": raw,
                "model": model_name,
            }
        except Exception:
            return {
                "status": "error",
                "json": None,
                "raw": raw,
                "model": model_name,
            }

    return {
        "status": "ok",
        "text": raw,
        "raw": raw,
        "model": model_name,
    }
