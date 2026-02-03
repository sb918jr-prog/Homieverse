class ArchitectBotHandler:
    """
    Role:
      - Interpret the task
      - Produce structured plans
      - Define subtasks
      - Set constraints and objectives
    """

    def handle(self, task: dict) -> dict:
        return {
            "bot": "architect",
            "status": "ok",
            "plan_summary": None,
            "long_horizon_plan": None,
            "constraints": [],
            "objectives": [],
            "generated_children": []
        }
