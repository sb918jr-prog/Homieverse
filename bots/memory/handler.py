class MemoryBotHandler:
    """
    Role:
      - Read/write long-term memory
      - Summarize, compress, or retrieve knowledge
      - No planning or execution
    """

    def handle(self, task: dict) -> dict:
        return {
            "bot": "memory",
            "status": "ok",
            "memory_operation": None,
            "memory_result": None
        }
