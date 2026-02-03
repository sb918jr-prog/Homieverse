import os

ROOT = r"F:\HomieverseAI\JarvisProject"
BOTS_DIR = os.path.join(ROOT, "bots")

PATCH_BLOCK = (
    "import sys, os\n"
    "ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))\n"
    "sys.path.insert(0, ROOT)\n\n"
)

def patch_main_py(path):
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    # If already patched, skip
    if "sys.path.insert(0, ROOT)" in content:
        return False

    # Insert patch at top
    new_content = PATCH_BLOCK + content

    with open(path, "w", encoding="utf-8") as f:
        f.write(new_content)

    return True


def main():
    print("=== HomieverseOS Bot Import Auto‑Patcher ===")
    print(f"Scanning: {BOTS_DIR}\n")

    patched = 0
    skipped = 0

    for bot_name in os.listdir(BOTS_DIR):
        bot_path = os.path.join(BOTS_DIR, bot_name)
        main_py = os.path.join(bot_path, "main.py")

        if not os.path.isdir(bot_path):
            continue
        if not os.path.exists(main_py):
            continue

        if patch_main_py(main_py):
            print(f"[PATCHED] {bot_name}/main.py")
            patched += 1
        else:
            print(f"[SKIPPED] {bot_name}/main.py (already patched)")
            skipped += 1

    print("\n=== DONE ===")
    print(f"Patched: {patched}")
    print(f"Skipped: {skipped}")
    print("Bots are now import‑correct.\n")


if __name__ == "__main__":
    main()
