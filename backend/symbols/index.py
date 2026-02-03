import os
import json
from symbols.extractor import extract_symbols


def build_symbol_index(repo_dir: str, repo_id: str) -> list[dict]:
    symbols = []

    for root, _, files in os.walk(repo_dir):
        for filename in files:
            if not filename.endswith((".ts", ".tsx")):
                continue

            abs_path = os.path.join(root, filename)
            rel_path = os.path.relpath(abs_path, repo_dir)

            try:
                with open(abs_path, "r", encoding="utf-8", errors="ignore") as f:
                    code = f.read()
            except Exception:
                continue

            symbols.extend(extract_symbols(code, rel_path))

    out_dir = f"storage/index/{repo_id}"
    os.makedirs(out_dir, exist_ok=True)

    with open(os.path.join(out_dir, "symbols.json"), "w", encoding="utf-8") as f:
        json.dump(symbols, f, indent=2)

    return symbols
