from fastapi import APIRouter
from pydantic import BaseModel

from services.clone_service import clone_repo
from services.redis_service import save_repo_meta
from utils.id_generator import generate_repo_id


router = APIRouter()


class RepoRequest(BaseModel):
    url: str
    branch: str


@router.post("/clone")
def clone_repo_api(data: RepoRequest):

    repo_id = generate_repo_id()

    path = clone_repo(
        data.url,
        data.branch,
        repo_id
    )

    save_repo_meta(
        repo_id,
        data.url,
        data.branch,
        path
    )

    return {
        "repo_id": repo_id,
        "path": path
    }