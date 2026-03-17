from fastapi import APIRouter

from services.redis_service import get_repo_meta
from services.scan_service import scan_repo
from services.tree_service import build_tree

router = APIRouter()

@router.post("/scan/{repo_id}")
def scan(repo_id: str):

    meta = get_repo_meta(repo_id)

    path = meta["path"]

    files = scan_repo(repo_id, path)

    tree = build_tree(repo_id, path)

    return {
        "files": len(files),
        "tree_nodes": len(tree)
    }