from llm.client import ask_llm
from utils.json_safe import extract_json
import json

PROFILE_PROMPT = """
You are an expert software architect.

From the following repository signals, extract a FACTUAL project profile.
Do NOT hallucinate.
If something is unknown, leave it empty.

Return ONLY valid JSON matching this schema.
Do not include explanations or markdown.

Schema:
{
  "project_name": "",
  "repository": "",
  "description": "",
  "primary_language": "",
  "frameworks": [],
  "project_type": "",
  "intended_audience": [],
  "core_problem": "",
  "entry_points": [],
  "has_cli": false,
  "has_api": false,
  "has_ui": false
}

Signals:
"""

def build_project_profile(signals: dict) -> dict:
    raw = ask_llm(PROFILE_PROMPT + json.dumps(signals, indent=2))
    return extract_json(raw)
