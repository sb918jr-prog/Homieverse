class AutomationBotHandler:
    """
    Role:
      - Execute automation routines
      - Trigger workflows, pipelines, or scheduled tasks
      - No planning or debugging
    """

    def handle(self, task: dict) -> dict:
        return {
            "bot": "automation",
            "status": "ok",
            "automation_result": None
        }
