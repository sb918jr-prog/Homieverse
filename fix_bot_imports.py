import os
from pathlib import Path

ROOT = Path(__file__).parent
BOTS_DIR = ROOT / "bots"

# Patterns to fix → (incorrect, correct)
REPLACEMENTS = [
    ("from protocol import", "from core.protocol import"),
    ("import protocol", "from core import protocol"),
    ("from router import", "from core.router import"),
    ("import router", "from core import router"),
]

def patch_file(path: Path):
    text = path.read_text(encoding="utf-8")
    original = text

    for old, new in REPLACEMENTS:
        if old in text:
            text = text.replace(old, new)

    if text != original:
        print(f"[PATCHED] {path}")
        path.write_text(text, encoding="utf-8")

def main():
    if not BOTS_DIR.exists():
        print(f"[ERROR] Bots directory not found: {BOTS_DIR}")
        return

    print("[SCAN] Searching for incorrect imports in bots...")
    for py in BOTS_DIR.rglob("*.py"):
        patch_file(py)

    print("[DONE] Import patching complete.")

if __name__ == "__main__":
    main()
