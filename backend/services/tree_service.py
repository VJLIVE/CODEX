import os
import json
from config import redis_client

def build_tree(repo_id, repo_path):

    tree = {}

    for root, dirs, files in os.walk(repo_path):

        rel = os.path.relpath(root, repo_path)

        tree[rel] = files

    redis_client.set(
        f"repo:{repo_id}:tree",
        json.dumps(tree)
    )

    return tree