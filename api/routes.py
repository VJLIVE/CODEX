from fastapi import APIRouter, Form
from ingestion.github import download_and_extract_repo
from ingestion.normalize import normalize_repo
from utils.hashing import repo_id_from_url
import shutil
import os
import json

router = APIRouter()


@router.post("/ingest")
def ingest_repo(repo_url: str = Form(...)):
    repo_id = repo_id_from_url(repo_url)
    storage_base = f"storage/repos/{repo_id}"

    if os.path.exists(storage_base):
        return {
            "repo_id": repo_id,
            "status": "already_ingested"
        }

    temp_dir = f"storage/tmp/{repo_id}"
    os.makedirs(temp_dir, exist_ok=True)

    extracted_root = download_and_extract_repo(repo_url, temp_dir)

    files = normalize_repo(extracted_root, storage_base)

    with open(os.path.join(storage_base, "files.json"), "w", encoding="utf-8") as f:
        json.dump(files, f, indent=2)

    shutil.rmtree(temp_dir)

    return {
        "repo_id": repo_id,
        "files_ingested": len(files)
    }
