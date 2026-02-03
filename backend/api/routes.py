from router.dispatcher import answer_question
from fastapi import APIRouter, Form, HTTPException
from ingestion.github import download_and_extract_repo
from ingestion.normalize import normalize_repo
from utils.hashing import repo_id_from_url
from memory.signals import extract_project_signals
from memory.profile import build_project_profile
from memory.store import save_project_profile
from symbols.index import build_symbol_index
from semantic.index import build_semantic_index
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

@router.post("/build-profile")
def build_profile(repo_id: str = Form(...)):
    repo_dir = f"storage/repos/{repo_id}"

    if not os.path.exists(repo_dir):
        raise HTTPException(status_code=404, detail="Repo not found")

    signals = extract_project_signals(repo_dir)

    try:
        profile = build_project_profile(signals)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to build project profile: {str(e)}"
        )

    save_project_profile(repo_id, profile)
    return profile

@router.post("/build-symbols")
def build_symbols(repo_id: str = Form(...)):
    repo_dir = f"storage/repos/{repo_id}"

    if not os.path.exists(repo_dir):
        raise HTTPException(status_code=404, detail="Repo not found")

    symbols = build_symbol_index(repo_dir, repo_id)

    return {
        "symbols_indexed": len(symbols)
    }

@router.post("/build-semantic")
def build_semantic(repo_id: str = Form(...)):
    count = build_semantic_index(repo_id)
    return {
        "semantic_chunks": count
    }

@router.post("/chat")
def chat(repo_id: str = Form(...), question: str = Form(...)):
    answer = answer_question(repo_id, question)
    return {
        "answer": answer
    }