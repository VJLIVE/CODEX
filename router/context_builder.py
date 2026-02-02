import json
import os

from semantic.search import semantic_search


def load_profile(repo_id: str) -> dict:
    path = f"storage/memory/{repo_id}/project_profile.json"
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def load_symbols(repo_id: str, name: str = None):
    path = f"storage/index/{repo_id}/symbols.json"
    if not os.path.exists(path):
        return []

    with open(path, "r", encoding="utf-8") as f:
        symbols = json.load(f)

    if name:
        return [s for s in symbols if s["symbol"].lower() == name.lower()]

    return symbols[:5]


def build_context(repo_id: str, intent: str, question: str) -> str:
    if intent == "overview":
        profile = load_profile(repo_id)
        return f"PROJECT PROFILE:\n{json.dumps(profile, indent=2)}"

    if intent == "structural":
        return "Use the symbol index to answer precisely."

    if intent == "behavioral":
        results = semantic_search(repo_id, question)
        return f"SEMANTIC CONTEXT:\n{json.dumps(results, indent=2)}"

    # mixed
    profile = load_profile(repo_id)
    semantic = semantic_search(repo_id, question)
    return f"""
PROJECT PROFILE:
{json.dumps(profile, indent=2)}

SEMANTIC CONTEXT:
{json.dumps(semantic, indent=2)}
""".strip()
