def get_model_for_role(role: str) -> str:
    role = (role or "").lower()

    # High reasoning / deep thinking
    HIGH_REASONING = "gpt-4.1"

    # Coding / engineering
    CODING_MODEL = "gpt-4.1-mini"

    # Safety / critique / evaluation
    SAFETY_MODEL = "gpt-4o-mini"

    # Default
    DEFAULT_MODEL = "gpt-4o-mini"

    if role in ["strategist", "planner", "architect", "synthesizer", "mission_manager"]:
        return HIGH_REASONING

    if role in ["engineer", "ui", "deployment"]:
        return CODING_MODEL

    if role in ["security", "guardian", "evaluator"]:
        return SAFETY_MODEL

    return DEFAULT_MODEL
