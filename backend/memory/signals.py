import json
import os


def safe_load_json(path: str):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        return {
            "_error": "invalid_json",
            "_message": str(e)
        }


def extract_project_signals(repo_dir: str):
    signals = {
        "readme": "",
        "package_json": {},
        "entry_files": [],
        "languages": {}
    }

    # README
    for name in ["README.md", "readme.md"]:
        path = os.path.join(repo_dir, name)
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                signals["readme"] = f.read()
            break

    # package.json (SAFE)
    pkg_path = os.path.join(repo_dir, "package.json")
    if os.path.exists(pkg_path):
        signals["package_json"] = safe_load_json(pkg_path)

    # Entry files + language stats
    for root, _, files in os.walk(repo_dir):
        for f in files:
            if f in {"index.js", "index.ts", "main.py", "app.py"}:
                signals["entry_files"].append(
                    os.path.relpath(os.path.join(root, f), repo_dir)
                )

            ext = os.path.splitext(f)[1]
            if ext:
                signals["languages"][ext] = signals["languages"].get(ext, 0) + 1

    return signals