class APIBotHandler:
    """
    Role:
      - Interface with external APIs
      - Fetch or send data
      - No planning or evaluation
    """

    def handle(self, task: dict) -> dict:
        return {
            "bot": "api",
            "status": "ok",
            "api_call": None,
            "api_result": None
        }
