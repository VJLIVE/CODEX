import json
import os

def save_project_profile(repo_id: str, profile: dict):
    base = f"storage/memory/{repo_id}"
    os.makedirs(base, exist_ok=True)

    with open(os.path.join(base, "project_profile.json"), "w") as f:
        json.dump(profile, f, indent=2)
