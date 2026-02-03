import sys
import subprocess
import os

# ----------------------------------------
# PATH HELPERS
# ----------------------------------------
ROOT = os.path.dirname(__file__)
VOICE_LOOP = os.path.join(ROOT, "voice", "voice_loop.py")


# ----------------------------------------
# BANNER
# ----------------------------------------
def print_banner():
    print(r"""
╔══════════════════════════════════════════════════════════╗
║                   HOMIEVERSE OS — CLI                    ║
║              The Shards Awaken At Your Call              ║
╚══════════════════════════════════════════════════════════╝
""")


# ----------------------------------------
# COMMAND IMPLEMENTATIONS
# ----------------------------------------
def run_voice():
    subprocess.run([sys.executable, VOICE_LOOP])


def run_demo():
    subprocess.run(["run_demo.bat"], shell=True)


def run_status():
    print("HomieverseOS Status:")
    print(" - Shards: architect, engineer, debugger, evaluator")
    print(" - Voice Mode: available")
    print(" - LLM: requires Ollama running")
    print(" - System: operational")


def run_shard(shard_name):
    shard_path = os.path.join(ROOT, "bots", f"{shard_name}.py")
    if not os.path.exists(shard_path):
        print(f"Shard '{shard_name}' not found.")
        return
    subprocess.run([sys.executable, shard_path])


def run_task_file(task_file):
    if not os.path.exists(task_file):
        print(f"Task file '{task_file}' not found.")
        return
    subprocess.run([sys.executable, "orchestrator_v2_bootstrap.py", task_file])


def run_doctor():
    print("\nRunning HomieverseOS Diagnostics...\n")

    print("Checking Python...")
    python_ok = subprocess.call("python --version", shell=True) == 0
    print(" ✔ Python OK" if python_ok else " ✖ Python missing")

    print("Checking Ollama...")
    ollama_ok = subprocess.call("curl http://127.0.0.1:11434/api/tags >nul 2>&1", shell=True) == 0
    print(" ✔ Ollama running" if ollama_ok else " ✖ Ollama not detected")

    print("\nDiagnostics complete.\n")


# ----------------------------------------
# HUD (AUTO-OPEN BROWSER)
# ----------------------------------------
def run_hud():
    server_path = os.path.join(ROOT, "dashboard", "server.py")

    # Start the HUD server
    subprocess.Popen([sys.executable, server_path])

    # Auto-open browser
    import webbrowser
    webbrowser.open("http://localhost:5000")

    print("HUD running at http://localhost:5000")


def show_help():
    print("""
╔══════════════════════════════════════════════╗
║              HOMIEVERSEOS — HELP             ║
╚══════════════════════════════════════════════╝

Available commands:

  homie help
      Show this help menu.

  homie demo
      Run the demo task and show the system lifecycle.

  homie status
      Display system status, shard readiness, and health.

  homie run <shard>
      Run a specific shard directly.

  homie run <task.json>
      Run a custom task file through the orchestrator.

  homie voice
      Launch voice mode (Whisper STT + Ollama LLM + TTS).

  homie doctor
      Run system diagnostics (Python, Ollama, dependencies).

  homie hud
      Launch the Homieverse HUD (local web dashboard).

Notes:
  • Voice mode requires Ollama installed and running.
  • Demo mode is the best first impression.
  • All commands can be run from any directory once installed.
""")


# ----------------------------------------
# MAIN ROUTER
# ----------------------------------------
def main():
    print_banner()

    if len(sys.argv) < 2:
        print("Usage: homie <command>")
        return

    command = sys.argv[1]

    if command == "voice":
        run_voice()

    elif command == "demo":
        run_demo()

    elif command == "help":
        show_help()

    elif command == "status":
        run_status()

    elif command == "doctor":
        run_doctor()

    elif command == "hud":
        run_hud()

    elif command == "run":
        if len(sys.argv) < 3:
            print("Usage: homie run <shard|task.json>")
            return

        target = sys.argv[2]

        if target.endswith(".json"):
            run_task_file(target)
        else:
            run_shard(target)

    else:
        print(f"Unknown command: {command}")
        print("Type 'homie help' to see available commands.")


if __name__ == "__main__":
    main()
