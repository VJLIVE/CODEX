import os
from config import redis_client

def scan_repo(repo_id, repo_path):

    files = []

    for root, dirs, filenames in os.walk(repo_path):

        for f in filenames:

            full_path = os.path.join(root, f)

            rel_path = os.path.relpath(full_path, repo_path)

            files.append(rel_path)

            with open(full_path, "r", errors="ignore") as file:
                content = file.read()

            key = f"repo:{repo_id}:file:{rel_path}"

            redis_client.set(key, content)

    redis_client.set(
        f"repo:{repo_id}:files",
        str(files)
    )

    return files