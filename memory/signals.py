import json
import os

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

    # package.json
    pkg_path = os.path.join(repo_dir, "package.json")
    if os.path.exists(pkg_path):
        with open(pkg_path, "r", encoding="utf-8") as f:
            signals["package_json"] = json.load(f)

    # Entry files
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
