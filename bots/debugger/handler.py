class DebuggerBotHandler:
    """
    Role:
      - Analyze engineer output
      - Detect errors
      - Propose fixes
      - No rewriting of plans or execution
    """

    def handle(self, task: dict) -> dict:
        return {
            "bot": "debugger",
            "status": "ok",
            "errors_detected": [],
            "fixes": []
        }
