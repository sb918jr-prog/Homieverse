import os

# ---------------------------------------------------------
# JARVIS PROJECT INITIALIZER
# Creates the full folder structure for the multi‑bot system
# ---------------------------------------------------------

ROOT = os.path.dirname(os.path.abspath(__file__))

FOLDERS = [
    "bots",
    "bots/orchestrator",
    "bots/architect",
    "bots/engineer",
    "bots/debugger",
    "bots/memory",
    "bots/api",
    "bots/ui",
    "bots/automation",
    "bots/security",
    "bots/cleanup",
    "bots/deployment",
    "bots/utility_ops",

    "workspace",
    "workspace/core",
    "workspace/services",
    "workspace/ui",

    "tasks",
    "tasks/pending",
    "tasks/in_progress",
    "tasks/done",

    "memory",
    "memory/logs",
    "memory/docs",

    "logs",

    "config",

    "tools"
]

def create_folders():
    print("\n[INIT] Creating Jarvis folder structure...\n")

    for folder in FOLDERS:
        path = os.path.join(ROOT, folder)
        if not os.path.exists(path):
            os.makedirs(path)
            print(f"[OK] Created: {path}")
        else:
            print(f"[SKIP] Exists:  {path}")

    print("\n[INIT] Folder structure ready.\n")


def create_placeholder_files():
    print("[INIT] Creating placeholder files...")

    placeholders = {
        "config/README.txt": "Configuration files go here.",
        "memory/README.txt": "Memory subsystem files go here.",
        "logs/README.txt": "Runtime logs go here.",
        "workspace/README.txt": "Generated modules and code go here.",
        "tasks/README.txt": "Task queues for bots.",
        "bots/README.txt": "Bot directories and runtimes."
    }

    for rel_path, content in placeholders.items():
        path = os.path.join(ROOT, rel_path)
        if not os.path.exists(path):
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
            print(f"[OK] Created: {path}")
        else:
            print(f"[SKIP] Exists:  {path}")

    print("\n[INIT] Placeholder files ready.\n")


if __name__ == "__main__":
    print("=======================================")
    print("   JARVIS PROJECT INITIALIZER (v1.0)   ")
    print("=======================================\n")

    create_folders()
    create_placeholder_files()

    print("[DONE] Initialization complete.\n")
