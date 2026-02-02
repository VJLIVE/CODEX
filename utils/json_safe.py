import json
import re

def extract_json(text: str) -> dict:
    """
    Extract the first valid JSON object from a string.
    Raises ValueError if none found.
    """
    if not text or not text.strip():
        raise ValueError("Empty LLM response")

    # Try direct parse first
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Try to extract JSON block
    match = re.search(r"\{[\s\S]*\}", text)
    if not match:
        raise ValueError("No JSON object found in LLM response")

    return json.loads(match.group())