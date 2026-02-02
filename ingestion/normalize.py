import os
import json
from ingestion.filters import should_include

def normalize_repo(root_dir: str, storage_dir: str):
    files = []

    for root, _, filenames in os.walk(root_dir):
        for name in filenames:
            rel_path = os.path.relpath(os.path.join(root, name), root_dir)

            if not should_include(rel_path):
                continue

            src = os.path.join(root, name)
            dest = os.path.join(storage_dir, rel_path)

            os.makedirs(os.path.dirname(dest), exist_ok=True)

            with open(src, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()

            with open(dest, "w", encoding="utf-8") as f:
                f.write(content)

            files.append({
                "path": rel_path,
                "size": len(content)
            })

    return files
