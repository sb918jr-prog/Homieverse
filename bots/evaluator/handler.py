class EvaluatorBotHandler:
    """
    Role:
      - Score task output
      - Provide structured feedback
      - No rewriting or debugging
    """

    def handle(self, task: dict) -> dict:
        return {
            "bot": "evaluator",
            "status": "ok",
            "score_primary": None,
            "score_secondary": None,
            "feedback": [],
            "quality_tier": None
        }
