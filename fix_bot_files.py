import os

ROOT = r"F:\HomieverseAI\JarvisProject"
BOTS_DIR = os.path.join(ROOT, "bots")

PATCH_BLOCK = (
    "import sys, os\n"
    "ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))\n"
    "sys.path.insert(0, ROOT)\n\n"
)

def clean_file(path):
    with open(path, "rb") as f:
        raw = f.read()

    # Remove UTF‑8 BOM if present
    if raw.startswith(b"\xef\xbb\xbf"):
        raw = raw[3:]

    text = raw.decode("utf-8", errors="replace")

    # Remove any stray U+FEFF inside the file
    text = text.replace("\ufeff", "")

    # Ensure patch block is at the very top
    if "sys.path.insert(0, ROOT)" not in text:
        text = PATCH_BLOCK + text

    with open(path, "w", encoding="utf-8") as f:
        f.write(text)

    return True


def main():
    print("=== Cleaning and Patching Bot Files ===\n")

    for bot in os.listdir(BOTS_DIR):
        bot_path = os.path.join(BOTS_DIR, bot)
        main_py = os.path.join(bot_path, "main.py")

        if os.path.isdir(bot_path) and os.path.exists(main_py):
            clean_file(main_py)
            print(f"[FIXED] {bot}/main.py")

    print("\n=== DONE ===")
    print("All bots cleaned, BOM removed, and import path fixed.\n")


if __name__ == "__main__":
    main()
