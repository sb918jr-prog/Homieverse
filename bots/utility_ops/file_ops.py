import os
import json
import shutil

# ---------------------------------------------------------
# FILE OPS MODULE
# Shared utility for all Jarvis bots
# ---------------------------------------------------------

def ensure_dir(path):
    """Create directory if it does not exist."""
    os.makedirs(path, exist_ok=True)


def read_text(path):
    """Read a text file safely."""
    if not os.path.exists(path):
        return ""
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def write_text(path, content):
    """Write text to a file, creating directories if needed."""
    ensure_dir(os.path.dirname(path))
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)


def append_text(path, content):
    """Append text to a file."""
    ensure_dir(os.path.dirname(path))
    with open(path, "a", encoding="utf-8") as f:
        f.write(content + "\n")


def read_json(path, default=None):
    """Read JSON safely."""
    if not os.path.exists(path):
        return default if default is not None else {}
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def write_json(path, data):
    """Write JSON safely."""
    ensure_dir(os.path.dirname(path))
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def move_file(src, dest_dir):
    """Move a file into a directory."""
    ensure_dir(dest_dir)
    dest = os.path.join(dest_dir, os.path.basename(src))
    shutil.move(src, dest)
    return dest


def copy_file(src, dest):
    """Copy a file to a new location."""
    ensure_dir(os.path.dirname(dest))
    shutil.copy2(src, dest)


def delete_file(path):
    """Delete a file if it exists."""
    if os.path.exists(path):
        os.remove(path)
