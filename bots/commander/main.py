import sys
sys.path.insert(0, r"F:\HomieverseAI\JarvisProject")

import asyncio
import websockets
import json
import uuid
import time
from collections import deque
from core.protocol import validate_message, PROTOCOL_VERSION

URI = "ws://localhost:8000"
BOT_NAME = "commander"

print(">>> COMMANDER BOT LOADED (Freeze‑Compliant, Logged, Corrected) <<<")


# ------------------------------------------------------------
# UTILITIES
# ------------------------------------------------------------
def new_id() -> str:
    return str(uuid.uuid4())


async def send_safe(ws, payload: dict):
    try:
        await ws.send(json.dumps(payload))
    except Exception:
        pass


# ------------------------------------------------------------
# LOW‑LEVEL TASK SEND/RECEIVE
# ------------------------------------------------------------
async def send_task_and_wait(ws, agent: str, action: str, args: dict, timeout: float = 60.0):
    task_id = new_id()
    task_msg = {
        "type": "task",
        "agent": agent,
        "role": agent,
        "action": action,
        "args": args or {},
        "task_id": task_id,
        "protocol_version": PROTOCOL_VERSION,
    }

    print("\n================ COMMANDER → BOT ==================")
    print(json.dumps(task_msg, indent=4))
    print("===================================================\n")

    await send_safe(ws, task_msg)

    while True:
        raw = await asyncio.wait_for(ws.recv(), timeout=timeout)
        try:
            msg = json.loads(raw)
            print("\n================ BOT → COMMANDER ==================")
            print(json.dumps(msg, indent=4))
            print("===================================================\n")
        except Exception:
            continue

        if msg.get("type") != "response":
            continue
        if msg.get("task_id") != task_id:
            continue
        if msg.get("bot_name") != agent:
            continue

        return msg


# ------------------------------------------------------------
# DEPENDENCY GRAPH
# ------------------------------------------------------------
def _build_dependency_graph(plan: list):
    graph = {}
    step_by_id = {}

    for idx, step in enumerate(plan):
        step_id = step.get("step_id", f"step_{idx}")
        step_by_id[step_id] = step
        graph[step_id] = set(step.get("depends_on", []))

    indegree = {node: 0 for node in graph}
    for deps in graph.values():
        for d in deps:
            indegree[d] = indegree.get(d, 0) + 1

    queue = deque([n for n, deg in indegree.items() if deg == 0])
    visited = 0

    while queue:
        node = queue.popleft()
        visited += 1
        for n, deps in graph.items():
            if node in deps:
                indegree[n] -= 1
                if indegree[n] == 0:
                    queue.append(n)

    if visited != len(graph):
        raise ValueError("Dependency cycle detected in plan")

    return graph, step_by_id


def _topological_batches(graph: dict):
    indegree = {node: 0 for node in graph}
    for deps in graph.values():
        for d in deps:
            indegree[d] = indegree.get(d, 0) + 1

    batches = []
    ready = [n for n, deg in indegree.items() if deg == 0]

    while ready:
        batch = ready
        batches.append(batch)
        next_ready = []
        for node in batch:
            for n, deps in graph.items():
                if node in deps:
                    indegree[n] -= 1
                    if indegree[n] == 0:
                        next_ready.append(n)
        ready = next_ready

    return batches


# ------------------------------------------------------------
# MEMORY & RELIABILITY
# ------------------------------------------------------------
def _update_memory(memory, bot, step_id, duration, success, attempts):
    bot_mem = memory.setdefault(bot, {"durations": [], "failures": 0, "retries": 0})
    bot_mem["durations"].append(duration)
    if not success:
        bot_mem["failures"] += 1
    bot_mem["retries"] += attempts - 1


def _compute_bot_reliability(memory):
    reliability = {}
    for bot, data in memory.items():
        total = len(data["durations"])
        failures = data["failures"]
        avg = sum(data["durations"]) / total if total else 0
        success_rate = (total - failures) / total if total else 0
        reliability[bot] = {
            "success_rate": success_rate,
            "average_duration": avg,
            "failure_rate": failures / total if total else 0,
        }
    return reliability


def _predict_step_risk(step, bot_reliability, synth_risk):
    bot = step.get("bot")
    rel = bot_reliability.get(bot, {})
    base = synth_risk or 0
    base += (1 - rel.get("success_rate", 1)) * 30
    base += (rel.get("average_duration", 0) / 10) * 10
    return min(100, int(base))


# ------------------------------------------------------------
# ADAPTIVE BATCHING
# ------------------------------------------------------------
def _adapt_batches(batches, step_by_id, bot_reliability, synth_risk):
    adapted = []
    for batch in batches:
        split = False
        for step_id in batch:
            step = step_by_id[step_id]
            bot = step.get("bot")
            rel = bot_reliability.get(bot, {})
            if rel.get("success_rate", 1) < 0.7 or rel.get("average_duration", 0) > 15:
                split = True
                break
        if split:
            for sid in batch:
                adapted.append([sid])
        else:
            adapted.append(batch)

    merged = []
    i = 0
    while i < len(adapted):
        cur = adapted[i]
        if i + 1 < len(adapted) and len(cur) + len(adapted[i + 1]) <= 4:
            merged.append(cur + adapted[i + 1])
            i += 2
        else:
            merged.append(cur)
            i += 1
    return merged


# ------------------------------------------------------------
# NESTED RESULT UNWRAP
# ------------------------------------------------------------
def _unwrap_result(block):
    while isinstance(block, dict) and "result" in block and "plan" not in block:
        block = block["result"]
    return block


# ------------------------------------------------------------
# HIGH‑LEVEL PIPELINE
# ------------------------------------------------------------
async def run_goal(ws, goal: str) -> dict:
    # 1) PLAN
    planner_resp = await send_task_and_wait(
        ws,
        agent="planner",
        action="plan_goal",
        args={"goal": goal},
        timeout=120.0,
    )

    outer = planner_resp.get("status")
    result_block = _unwrap_result(planner_resp.get("result"))

    if not isinstance(result_block, dict):
        return {"status": "error", "stage": "planner", "error": "Invalid planner response"}

    inner = result_block.get("status", outer)
    if outer not in ("ok", "success") or inner not in ("ok", "success"):
        return {"status": "error", "stage": "planner", "error": "Planner failed"}

    plan = result_block.get("plan", [])
    if not isinstance(plan, list):
        return {"status": "error", "stage": "planner", "error": "Invalid plan format"}

    execution_context = {"memory": {}, "workflow_metrics": {}, "predictions": {}}
    step_results = []
    results_by_bot = {}
    overall_start = time.time()

    # 2) GRAPH
    try:
        dep_graph, step_by_id = _build_dependency_graph(plan)
    except ValueError as e:
        return {"status": "error", "stage": "dependency_analysis", "error": str(e)}

    batches = _topological_batches(dep_graph)

    # 3) EXECUTE
    for batch_idx, raw_batch in enumerate(batches):
        bot_reliability = _compute_bot_reliability(execution_context["memory"])
        synth_risk = execution_context["predictions"].get("synth_risk", 0)
        adapted_batches = _adapt_batches([raw_batch], step_by_id, bot_reliability, synth_risk)

        for sub_batch in adapted_batches:
            coros = []
            meta_info = []

            for step_id in sub_batch:
                step = step_by_id[step_id]
                bot = step.get("bot")
                action = step.get("action")
                base_args = step.get("args", {})
                critical = step.get("critical", True)

                args = dict(base_args)
                args["context"] = {
                    "previous_results": dict(execution_context),
                    "metrics": execution_context["workflow_metrics"],
                    "memory": execution_context["memory"],
                    "predictions": {
                        "risk": _predict_step_risk(step, bot_reliability, synth_risk),
                        "bot_reliability": bot_reliability.get(bot, {}),
                    },
                }

                coro = send_task_and_wait(ws, bot, action, args, timeout=300.0)
                coros.append(coro)

                meta_info.append({
                    "step_id": step_id,
                    "bot": bot,
                    "action": action,
                    "critical": critical,
                    "start_time": time.time(),
                    "end_time": None,
                    "duration": None,
                    "attempts": 1,
                    "status": None,
                    "result": None,
                })

            responses = await asyncio.gather(*coros, return_exceptions=True)

            for meta, resp in zip(meta_info, responses):
                meta["end_time"] = time.time()
                meta["duration"] = meta["end_time"] - meta["start_time"]

                if isinstance(resp, Exception):
                    meta["status"] = "failed"
                    meta["result"] = {"error": str(resp)}
                else:
                    meta["status"] = "success" if resp.get("status") in ("ok", "success") else "failed"
                    meta["result"] = resp.get("result")

                    if resp.get("status") in ("ok", "success"):
                        bot_name = resp.get("bot_name")
                        results_by_bot[bot_name] = resp.get("result")
                        execution_context[bot_name] = resp.get("result")

                _update_memory(
                    execution_context["memory"],
                    meta["bot"],
                    meta["step_id"],
                    meta["duration"],
                    meta["status"] == "success",
                    meta["attempts"],
                )

                step_results.append(meta)

                if meta["status"] == "failed" and meta["critical"]:
                    return {
                        "status": "error",
                        "stage": "execution",
                        "failed_step": meta["step_id"],
                        "plan": plan,
                        "steps": step_results,
                        "execution_context": execution_context,
                    }

        execution_context["workflow_metrics"][f"batch_{batch_idx}"] = {
            "steps": raw_batch,
            "duration": time.time() - overall_start,
        }

    # 4) SYNTHESIZER
    synth_resp = await send_task_and_wait(
        ws,
        agent="synthesizer",
        action="synthesize_results",
        args={
            "goal": goal,
            "plan": plan,
            "steps": step_results,
            "results_by_bot": results_by_bot,
            "execution_context": execution_context,
        },
        timeout=120.0,
    )

    if synth_resp.get("status") != "ok":
        return {"status": "error", "stage": "synthesizer", "error": "Synthesizer failed"}

    final_result = synth_resp.get("result", {})

    return {
        "status": "ok",
        "goal": goal,
        "plan": plan,
        "steps": step_results,
        "results_by_bot": results_by_bot,
        "execution_context": execution_context,
        "synthesized": final_result,
    }


# ------------------------------------------------------------
# TASK HANDLER
# ------------------------------------------------------------
async def handle_commander_task(ws, action: str, args: dict) -> dict:
    if action == "interpret":
        goal = args.get("text", "").replace("HUD › ", "").strip()
        return await run_goal(ws, goal)

    if action == "run_goal":
        goal = args.get("goal", "").strip()
        return await run_goal(ws, goal)

    return {"status": "error", "error": f"Unknown commander action '{action}'"}


# ------------------------------------------------------------
# MAIN LOOP
# ------------------------------------------------------------
async def commander_bot():
    print(f"[{BOT_NAME}] Connecting to server…")
    async with websockets.connect(URI) as ws:
        print(f"[{BOT_NAME}] Connected.")

        await ws.send(json.dumps({
            "type": "register",
            "role": BOT_NAME,
            "protocol_version": PROTOCOL_VERSION,
        }))

        while True:
            raw = await ws.recv()
            try:
                msg = json.loads(raw)
                print("\n================ RAW → COMMANDER ==================")
                print(json.dumps(msg, indent=4))
                print("===================================================\n")
            except Exception:
                continue

            if msg.get("type") != "task":
                continue

            target = msg.get("agent") or msg.get("role")
            if target != BOT_NAME:
                continue

            if not validate_message(msg):
                print("[commander] Invalid message rejected:", msg)
                continue

            task_id = msg["task_id"]
            action = msg["action"]
            args = msg.get("args", {})

            try:
                result = await handle_commander_task(ws, action, args)
                status = "ok" if result.get("status") == "ok" else "failed"
            except Exception as e:
                status = "failed"
                result = {"status": "error", "error": str(e)}

            response = {
                "type": "response",
                "bot_name": BOT_NAME,
                "status": status,
                "result": result,
                "task_id": task_id,
                "protocol_version": PROTOCOL_VERSION,
            }

            await send_safe(ws, response)


# ------------------------------------------------------------
# ENTRYPOINT
# ------------------------------------------------------------
if __name__ == "__main__":
    asyncio.run(commander_bot())
