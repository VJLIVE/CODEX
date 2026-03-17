from fastapi import APIRouter

from services.search_service import search_repo, regex_search

router = APIRouter()


@router.get("/search/{repo_id}")
def search(repo_id: str, q: str):

    result = search_repo(repo_id, q)

    return {
        "matches": result
    }


@router.get("/regex/{repo_id}")
def regex(repo_id: str, pattern: str):

    result = regex_search(repo_id, pattern)

    return {
        "matches": result
    }