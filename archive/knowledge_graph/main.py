import json
import time
from pathlib import Path

BOT_NAME = "knowledge_graph"


# ---------------------------------------------------------
# GRAPH STORAGE
# ---------------------------------------------------------

def _graph_root():
    base = Path(".").resolve()
    root = base / "knowledge_graph_store"
    root.mkdir(parents=True, exist_ok=True)
    return root

def _graph_file():
    return _graph_root() / "graph.json"

def _load_graph():
    path = _graph_file()
    if not path.exists():
        return {"entities": {}, "relations": []}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except:
        return {"entities": {}, "relations": []}

def _save_graph(graph):
    path = _graph_file()
    path.write_text(json.dumps(graph, indent=2, ensure_ascii=False), encoding="utf-8")


# ---------------------------------------------------------
# GRAPH OPERATIONS
# ---------------------------------------------------------

def add_entity(entity_id: str, entity_type: str, attributes: dict):
    graph = _load_graph()

    graph["entities"][entity_id] = {
        "type": entity_type,
        "attributes": attributes,
        "created": time.time()
    }

    _save_graph(graph)
    return True


def add_relation(source: str, relation: str, target: str, metadata: dict = None):
    graph = _load_graph()

    graph["relations"].append({
        "source": source,
        "relation": relation,
        "target": target,
        "metadata": metadata or {},
        "timestamp": time.time()
    })

    _save_graph(graph)
    return True


def query_entity(entity_id: str):
    graph = _load_graph()
    return graph["entities"].get(entity_id)


def query_relations(entity_id: str):
    graph = _load_graph()
    return [
        r for r in graph["relations"]
        if r["source"] == entity_id or r["target"] == entity_id
    ]


def search_by_type(entity_type: str):
    graph = _load_graph()
    return {
        k: v for k, v in graph["entities"].items()
        if v["type"] == entity_type
    }


def search_by_attribute(key: str, value: str):
    graph = _load_graph()
    return {
        k: v for k, v in graph["entities"].items()
        if v["attributes"].get(key) == value
    }


# ---------------------------------------------------------
# INGESTION FROM OTHER BOTS
# ---------------------------------------------------------

def ingest(task_output: dict):
    """
    Converts bot outputs into graph nodes + relationships.
    """

    graph = _load_graph()

    task_id = task_output.get("task_id")
    if not task_id:
        return False

    # Create entity for the task
    add_entity(
        entity_id=task_id,
        entity_type="task",
        attributes={
            "timestamp": time.time(),
            "bots_involved": task_output.get("history", []),
            "score": task_output.get("score"),
            "ui_type": task_output.get("ui_type"),
            "endpoint": task_output.get("endpoint"),
            "risk": task_output.get("risk"),
        }
    )

    # Link subtasks
    if "generated_subtasks" in task_output:
        for sub in task_output["generated_subtasks"]:
            add_relation(task_id, "generates_subtask", sub["id"])

    # Link scenarios
    if "scenarios" in task_output:
        for s in task_output["scenarios"]:
            add_relation(task_id, "has_scenario", s["type"], {"prob": s["probability"]})

    # Link threats
    if "threats" in task_output:
        for t in task_output["threats"]:
            add_relation(task_id, "has_threat", t)

    # Link mitigations
    if "mitigations" in task_output:
        for m in task_output["mitigations"]:
            add_relation(task_id, "has_mitigation", m)

    # Link UI components
    if "components" in task_output:
        for c in task_output["components"]:
            add_relation(task_id, "uses_component", c["type"])

    # Link API schemas
    if "request_schema" in task_output:
        add_relation(task_id, "defines_request_schema", "schema")

    if "response_schema" in task_output:
        add_relation(task_id, "defines_response_schema", "schema")

    return True


# ---------------------------------------------------------
# AUTONOMY v3 API
# ---------------------------------------------------------

def handle_request(request: dict) -> dict:
    action = request.get("action")

    if action == "add_entity":
        add_entity(
            request["entity_id"],
            request["entity_type"],
            request.get("attributes", {})
        )
        return {"success": True}

    if action == "add_relation":
        add_relation(
            request["source"],
            request["relation"],
            request["target"],
            request.get("metadata")
        )
        return {"success": True}

    if action == "query_entity":
        return {"entity": query_entity(request["entity_id"])}

    if action == "query_relations":
        return {"relations": query_relations(request["entity_id"])}

    if action == "search_by_type":
        return {"results": search_by_type(request["entity_type"])}

    if action == "search_by_attribute":
        return {"results": search_by_attribute(request["key"], request["value"])}

    if action == "ingest":
        ingest(request.get("task_output", {}))
        return {"success": True}

    return {"error": "unknown_action"}
