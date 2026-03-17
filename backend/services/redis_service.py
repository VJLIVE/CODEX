from config import redis_client


def save_repo_meta(repo_id, url, branch, path):

    key = f"repo:{repo_id}:meta"

    redis_client.hset(
        key,
        mapping={
            "url": url,
            "branch": branch,
            "path": path
        }
    )


def get_repo_meta(repo_id):

    key = f"repo:{repo_id}:meta"

    return redis_client.hgetall(key)