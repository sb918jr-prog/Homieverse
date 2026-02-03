import os
import re

ROOT = r"F:\HomieverseAI\JarvisProject"
BOTS_DIR = os.path.join(ROOT, "bots")

PATCH_BLOCK = (
    "import sys, os\n"
    "ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))\n"
    "sys.path.insert(0, ROOT)\n\n"
)

def fix_file(path):
    with open(path, "rb") as f:
        raw = f.read()

    # Remove UTF‑8 BOM if present
    if raw.startswith(b"\xef\xbb\xbf"):
        raw = raw[3:]

    text = raw.decode("utf-8", errors="replace")

    # Remove stray U+FEFF inside file
    text = text.replace("\ufeff", "")

    # Split into lines
    lines = text.splitlines()

    # Remove existing patch block if present anywhere
    lines = [line for line in lines if "sys.path.insert(0, ROOT)" not in line and "ROOT =" not in line]

    # Separate imports from the rest
    import_lines = []
    other_lines = []
    import_pattern = re.compile(r"^\s*(import|from)\s+")

    for line in lines:
        if import_pattern.match(line):
            import_lines.append(line)
        else:
            other_lines.append(line)

    # Rebuild file with patch block at the top
    new_text = PATCH_BLOCK + "\n".join(import_lines) + "\n\n" + "\n".join(other_lines)

    with open(path, "w", encoding="utf-8") as f:
        f.write(new_text)

    return True


def main():
    print("=== FINAL BOT PATCHER ===\n")

    for bot in os.listdir(BOTS_DIR):
        bot_path = os.path.join(BOTS_DIR, bot)
        main_py = os.path.join(bot_path, "main.py")

        if os.path.isdir(bot_path) and os.path.exists(main_py):
            fix_file(main_py)
            print(f"[FIXED] {bot}/main.py")

    print("\n=== DONE ===")
    print("All bots cleaned, imports reordered, BOM removed, and core import path fixed.\n")


if __name__ == "__main__":
    main()
