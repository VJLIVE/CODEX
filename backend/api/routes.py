from router.dispatcher import answer_question
from fastapi import APIRouter, Form, HTTPException
from fastapi.responses import StreamingResponse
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
import asyncio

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

@router.post("/analyze")
async def analyze(repo_url: str = Form(...)):
    """
    Complete analysis pipeline with streaming status updates
    """
    async def generate_status():
        try:
            # Step 1: Ingest
            yield f"data: {json.dumps({'step': 'ingest', 'status': 'started'})}\n\n"
            await asyncio.sleep(0)
            
            repo_id = repo_id_from_url(repo_url)
            storage_base = f"storage/repos/{repo_id}"

            if os.path.exists(storage_base):
                yield f"data: {json.dumps({'step': 'ingest', 'status': 'completed', 'repo_id': repo_id, 'message': 'Already ingested'})}\n\n"
                await asyncio.sleep(0)
            else:
                temp_dir = f"storage/tmp/{repo_id}"
                os.makedirs(temp_dir, exist_ok=True)

                extracted_root = download_and_extract_repo(repo_url, temp_dir)
                files = normalize_repo(extracted_root, storage_base)

                with open(os.path.join(storage_base, "files.json"), "w", encoding="utf-8") as f:
                    json.dump(files, f, indent=2)

                shutil.rmtree(temp_dir)

                yield f"data: {json.dumps({'step': 'ingest', 'status': 'completed', 'repo_id': repo_id, 'files_ingested': len(files)})}\n\n"
                await asyncio.sleep(0)

            # Step 2: Build Profile
            yield f"data: {json.dumps({'step': 'profile', 'status': 'started'})}\n\n"
            await asyncio.sleep(0)
            
            repo_dir = f"storage/repos/{repo_id}"
            signals = extract_project_signals(repo_dir)
            profile = build_project_profile(signals)
            save_project_profile(repo_id, profile)
            
            yield f"data: {json.dumps({'step': 'profile', 'status': 'completed', 'profile': profile})}\n\n"
            await asyncio.sleep(0)

            # Step 3: Build Symbols
            yield f"data: {json.dumps({'step': 'symbols', 'status': 'started'})}\n\n"
            await asyncio.sleep(0)
            
            symbols = build_symbol_index(repo_dir, repo_id)
            
            yield f"data: {json.dumps({'step': 'symbols', 'status': 'completed', 'symbols_indexed': len(symbols)})}\n\n"
            await asyncio.sleep(0)

            # Step 4: Build Semantic Index
            yield f"data: {json.dumps({'step': 'semantic', 'status': 'started'})}\n\n"
            await asyncio.sleep(0)
            
            semantic_count = build_semantic_index(repo_id)
            
            yield f"data: {json.dumps({'step': 'semantic', 'status': 'completed', 'semantic_chunks': semantic_count})}\n\n"
            await asyncio.sleep(0)

            # Final completion
            yield f"data: {json.dumps({'step': 'complete', 'status': 'success', 'repo_id': repo_id})}\n\n"

        except Exception as e:
            yield f"data: {json.dumps({'step': 'error', 'status': 'failed', 'error': str(e)})}\n\n"

    return StreamingResponse(generate_status(), media_type="text/event-stream")

@router.post("/chat")
def chat(repo_id: str = Form(...), question: str = Form(...)):
    answer = answer_question(repo_id, question)
    return {
        "answer": answer
    }