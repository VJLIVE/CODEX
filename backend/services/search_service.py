from config import redis_client
import re


def search_repo(repo_id, query):

    files_key = f"repo:{repo_id}:files"

    files = redis_client.get(files_key)

    if not files:
        return []

    files = eval(files)

    results = []

    for path in files:

        key = f"repo:{repo_id}:file:{path}"

        content = redis_client.get(key)

        if not content:
            continue

        if query.lower() in content.lower():
            results.append(path)

    return results


def regex_search(repo_id, pattern):

    files_key = f"repo:{repo_id}:files"

    files = eval(redis_client.get(files_key))

    results = []

    for path in files:

        key = f"repo:{repo_id}:file:{path}"

        content = redis_client.get(key)

        if not content:
            continue

        if re.search(pattern, content):
            results.append(path)

    return results