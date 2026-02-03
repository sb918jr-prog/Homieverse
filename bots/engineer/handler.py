class EngineerBotHandler:
    """
    Role:
      - Convert plans into code, scripts, or artifacts
      - Produce implementation output
      - No debugging, no evaluation
    """

    def handle(self, task: dict) -> dict:
        return {
            "bot": "engineer",
            "status": "ok",
            "implementation": None,
            "runtime_notes": None
        }
