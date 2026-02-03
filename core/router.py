import re
from typing import Dict, Any, Optional

from core.logger import log_event, log_error


ROUTING_TABLE = [
    {"pattern": r"\bdeploy|\bproduction|\bserver|\binfra", "bot": "deployment"},
    {"pattern": r"\bapi|\bendpoints?|\brequest|\bresponse", "bot": "api"},
    {"pattern": r"\bplan|\broadmap|\bstrategy|\bgoal", "bot": "architect"},
    {"pattern": r"\bcode|\brefactor|\bbug|\btraceback|\bexception", "bot": "engineer"},
    {"pattern": r"\btest|\bvalidate|\bverify|\bassert", "bot": "evaluator"},
    {"pattern": r"\btask|\bworkflow|\bautomation|\bschedule", "bot": "automation"},
    {"pattern": r"\bmemory|\brecall|\bcontext|\bhistory", "bot": "memory"},
    {"pattern": r"\bchat|\bui|\binterface|\bfrontend", "bot": "ui"},
]


def route_task(task: Dict[str, Any]) -> Optional[str]:
    """
    Decide which bot should handle a task.
    Returns a bot name (string) or None if no match.
    """
    try:
        desc = (task.get("description") or "") + " " + (task.get("goal") or "")
        desc = desc.lower()

        for rule in ROUTING_TABLE:
            if re.search(rule["pattern"], desc):
                bot = rule["bot"]
                log_event("router", "task_routed", {
                    "task_id": task.get("id"),
                    "bot": bot,
                    "pattern": rule["pattern"],
                })
                return bot

        log_event("router", "task_routed_default", {
            "task_id": task.get("id"),
            "bot": "architect",
        })
        return "architect"

    except Exception as e:
        log_error("router", f"route_task_failed: {e}", {"task_id": task.get("id")})
        return None
