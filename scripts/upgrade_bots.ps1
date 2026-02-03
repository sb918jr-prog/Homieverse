$root = "F:\HomieverseAI\JarvisProject\bots"

$coreBots = @(
    "architect",
    "engineer",
    "debugger",
    "evaluator",
    "api",
    "ui",
    "memory",
    "automation",
    "deployment"
)

$template = @"
import json
import time
from pathlib import Path
from core.logger import log_event, log_error
from core.knowledge_sync import publish_insight

BOT_NAME = "<BOT_NAME>"

def load_task(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:
        log_error(BOT_NAME, f"task_load_failed: {e}", {"file": str(path)})
        return None

def save_result(task_id: str, result: dict, done_dir: Path):
    done_dir.mkdir(parents=True, exist_ok=True)
    out = done_dir / f"{task_id}.json"
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")

def reason(task: dict) -> dict:
    try:
        return {
            "success": True,
            "output": f"{BOT_NAME} processed: {task.get('description', '')}",
            "error": "",
            "meta": {"bot": BOT_NAME}
        }
    except Exception as e:
        return {
            "success": False,
            "output": "",
            "error": str(e),
            "meta": {"bot": BOT_NAME}
        }

def run_bot():
    base = Path(".").resolve()
    pending = base / "tasks" / "pending"
    done = base / "tasks" / "done"

    while True:
        tasks = list(pending.glob("*.json"))
        if not tasks:
            time.sleep(1)
            continue

        for task_file in tasks:
            task = load_task(task_file)
            if not task:
                task_file.unlink(missing_ok=True)
                continue

            task_id = task.get("id", "unknown")

            publish_insight({
                "bot": BOT_NAME,
                "event": "task_started",
                "task_id": task_id
            })

            result = reason(task)

            publish_insight({
                "bot": BOT_NAME,
                "event": "task_completed",
                "task_id": task_id,
                "success": result["success"]
            })

            save_result(task_id, result, done)
            task_file.unlink(missing_ok=True)

if __name__ == "__main__":
    run_bot()
"@

foreach ($bot in $coreBots) {
    $botPath = Join-Path $root $bot
    $mainFile = Join-Path $botPath "main.py"

    if (Test-Path $mainFile) {
        Write-Host "Upgrading $bot..."
        $content = $template.Replace("<BOT_NAME>", $bot)
        Set-Content -Path $mainFile -Value $content -Encoding UTF8
    } else {
        Write-Host "Skipping $bot (no main.py found)"
    }
}

Write-Host "Upgrade complete."
