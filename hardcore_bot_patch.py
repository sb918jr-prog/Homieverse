import os
import re

PROJECT_ROOT = r"F:\HomieverseAI\JarvisProject"
BOTS_DIR = os.path.join(PROJECT_ROOT, "bots")

HEADER = (
    "import sys\n"
    f"sys.path.insert(0, r\"{PROJECT_ROOT}\")\n\n"
)

def patch_file(path):
    with open(path, "rb") as f:
        raw = f.read()

    # Strip BOM if present
    if raw.startswith(b"\xef\xbb\xbf"):
        raw = raw[3:]

    text = raw.decode("utf-8", errors="replace")
    text = text.replace("\ufeff", "")

    lines = text.splitlines()

    # Drop any existing sys.path/ROOT hack lines
    cleaned = []
    for line in lines:
        if "sys.path.insert(" in line or "ROOT =" in line:
            continue
        cleaned.append(line)

    # Separate imports from the rest
    import_lines = []
    other_lines = []
    import_pattern = re.compile(r"^\s*(import|from)\s+")

    for line in cleaned:
        if import_pattern.match(line):
            import_lines.append(line)
        else:
            other_lines.append(line)

    new_text = HEADER + "\n".join(import_lines) + "\n\n" + "\n".join(other_lines)

    with open(path, "w", encoding="utf-8") as f:
        f.write(new_text)

    return True


def main():
    print("=== HARDCORE BOT PATCHER ===\n")

    for bot in os.listdir(BOTS_DIR):
        bot_path = os.path.join(BOTS_DIR, bot)
        main_py = os.path.join(bot_path, "main.py")

        if os.path.isdir(bot_path) and os.path.exists(main_py):
            patch_file(main_py)
            print(f"[FIXED] {bot}/main.py")

    print("\n=== DONE ===")
    print("All bots now hard‑wired to project root.\n")


if __name__ == "__main__":
    main()
