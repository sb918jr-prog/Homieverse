import sys
import traceback
import multiprocessing


# ---------------------------------------------------------
# RESTRICTED EXECUTION ENVIRONMENT
# ---------------------------------------------------------

SAFE_BUILTINS = {
    "abs": abs,
    "min": min,
    "max": max,
    "sum": sum,
    "len": len,
    "range": range,
    "enumerate": enumerate,
    "sorted": sorted,
    "map": map,
    "filter": filter,
    "any": any,
    "all": all,
    "zip": zip
}

# No imports, no file I/O, no OS access
SAFE_GLOBALS = {
    "__builtins__": SAFE_BUILTINS
}


# ---------------------------------------------------------
# SANDBOX EXECUTION WORKER
# ---------------------------------------------------------

def _sandbox_worker(code: str, input_data: dict, return_dict):
    """
    Executes code inside a restricted environment.
    Runs in a separate process to enforce safety.
    """

    local_env = {"input": input_data, "output": None}

    try:
        exec(code, SAFE_GLOBALS, local_env)
        return_dict["result"] = local_env.get("output")
        return_dict["error"] = None

    except Exception as e:
        return_dict["result"] = None
        return_dict["error"] = "".join(traceback.format_exception_only(type(e), e))


# ---------------------------------------------------------
# PUBLIC SANDBOX API
# ---------------------------------------------------------

def run_in_sandbox(code: str, input_data: dict, timeout: float = 2.0) -> dict:
    """
    Safely executes engineer/debugger code.
    Returns:
        {
            "success": bool,
            "result": any,
            "error": str | None
        }
    """

    manager = multiprocessing.Manager()
    return_dict = manager.dict()

    proc = multiprocessing.Process(
        target=_sandbox_worker,
        args=(code, input_data, return_dict)
    )

    proc.start()
    proc.join(timeout)

    if proc.is_alive():
        proc.terminate()
        return {
            "success": False,
            "result": None,
            "error": "Execution timed out"
        }

    if return_dict.get("error"):
        return {
            "success": False,
            "result": None,
            "error": return_dict["error"]
        }

    return {
        "success": True,
        "result": return_dict.get("result"),
        "error": None
    }
