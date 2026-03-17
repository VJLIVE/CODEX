from git import Repo
import os

REPO_DIR = "repos"


def clone_repo(url, branch, repo_id):

    path = os.path.join(REPO_DIR, repo_id)

    Repo.clone_from(
        url,
        path,
        branch=branch,
        depth=1
    )

    return path