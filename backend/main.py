from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import os
import json
import re

from repo_utils import clone_repo
from ollama_utils import ask_ollama, ask_ollama_stream
from repo_indexer import build_index, load_index, get_files_from_index, generate_repo_summary

app = FastAPI()

# CORS (for frontend)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_REPO_PATH = "./repos"


# =========================
# MODELS
# =========================
class CloneRequest(BaseModel):
    github_url: str


class ChatRequest(BaseModel):
    repo: str
    question: str


# =========================
# FILE SELECTION (NO AI)
# =========================
def find_candidate_files(repo_path, question, max_files=8):
    keywords = re.findall(r'\w+', question.lower())
    scored_files = []
    
    # Enhanced keyword patterns for deep dive
    database_keywords = ['database', 'db', 'mongo', 'sql', 'postgres', 'mysql', 'redis', 'storage']
    config_keywords = ['config', 'env', 'settings', 'setup']
    model_keywords = ['model', 'schema', 'entity', 'type', 'interface']
    
    question_lower = question.lower()
    is_database_question = any(kw in question_lower for kw in database_keywords)
    is_config_question = any(kw in question_lower for kw in config_keywords)
    is_overview_question = any(word in question_lower for word in ['what', 'overview', 'about', 'explain', 'describe', 'project'])

    for dirpath, _, filenames in os.walk(repo_path):
        for file in filenames:
            rel_path = os.path.relpath(os.path.join(dirpath, file), repo_path)
            rel_lower = rel_path.lower()
            filename_lower = file.lower()
            
            # Skip unwanted directories
            if any(kw in rel_lower for kw in ['node_modules/', 'dist/', 'build/', '.next/', 'venv/', '__pycache__/', '.git/']):
                continue
            
            # Skip test files unless specifically asked
            if 'test' not in question_lower and any(kw in rel_lower for kw in ['/test/', '/tests/', '__test__', '.test.', '.spec.', '/spec/']):
                continue
            
            # Initialize score
            score = 0
            
            # PRIORITY SCORING SYSTEM
            
            # Priority 1: README (always high priority)
            if filename_lower.startswith("readme"):
                score += 100
            
            # Priority 2: Package/dependency files (for tech stack)
            if filename_lower in ['package.json', 'requirements.txt', 'composer.json', 'cargo.toml', 'go.mod', 'pom.xml']:
                score += 90
            
            # Priority 3: Main entry files (CRITICAL for overview)
            if is_overview_question:
                entry_patterns = [
                    'src/main.', 'src/app.', 'src/index.', 
                    'app/page.', 'app/layout.', 'app/index.',
                    '/main.py', '/app.py', '/index.ts', '/index.js', '/app.ts', '/app.js',
                    'src/App.vue', 'src/App.tsx', 'src/App.jsx'
                ]
                if any(pattern in rel_path for pattern in entry_patterns):
                    score += 80
                
                # API routes and controllers (show functionality)
                if any(kw in rel_lower for kw in ['/api/', '/routes/', '/router/', '/controllers/', '/endpoints/']):
                    score += 70
                
                # Pages and views (show features)
                if any(kw in rel_lower for kw in ['/pages/', '/views/', '/screens/']):
                    score += 60
                
                # Components (show UI features)
                if '/components/' in rel_lower and filename_lower.endswith(('.vue', '.tsx', '.jsx')):
                    score += 50
                
                # Any file in src/ or app/ directories
                if any(dir in rel_lower for dir in ['src/', 'app/', 'lib/']):
                    score += 40
            
            # Priority 4: Database-related files
            if is_database_question or is_overview_question:
                if any(kw in rel_lower for kw in ['model', 'schema', 'db', 'database', 'mongo', 'prisma', 'entity', 'migration']):
                    score += 65
            
            # Priority 5: Config files (lower priority for overview)
            if is_config_question:
                if any(kw in filename_lower for kw in ['.env', 'config', 'settings', '.yml', '.yaml', '.toml']):
                    score += 55
            elif is_overview_question:
                # For overview, config files get LOWER priority
                if filename_lower in ['vite.config.ts', 'vite.config.js', 'webpack.config.js', 'eslint.config.ts', 
                                     'eslint.config.js', 'prettier.config.js', 'tsconfig.json', 'postcss.config.cjs']:
                    score += 10  # Very low priority
            
            # Keyword matching bonus
            score += sum(3 for kw in keywords if kw in rel_lower)
            
            # File type bonuses
            if filename_lower.endswith(('.py', '.ts', '.js', '.tsx', '.jsx', '.go', '.rs', '.java', '.vue')):
                score += 5
            
            # Only add files with positive scores
            if score > 0:
                scored_files.append((score, rel_path))

    # Sort by score (highest first)
    scored_files.sort(reverse=True, key=lambda x: x[0])
    
    # Debug: Print top scored files
    print(f"\n=== FILE SELECTION DEBUG ===")
    print(f"Question: {question}")
    print(f"Is overview: {is_overview_question}")
    print(f"\nTop 20 scored files:")
    for i, (score, path) in enumerate(scored_files[:20], 1):
        print(f"{i}. [{score:3d}] {path}")
    print(f"=== END DEBUG ===\n")
    
    # Take top N files
    selected = [f for _, f in scored_files[:max_files]]
    
    return selected


# =========================
# ROUTES
# =========================
@app.post("/clone")
def clone(req: CloneRequest):
    try:
        repo_name = clone_repo(req.github_url, BASE_REPO_PATH)
        repo_path = os.path.join(BASE_REPO_PATH, repo_name)

        # Build the file index immediately after cloning
        index = build_index(repo_path, repo_name)

        # Generate and cache the repo summary in the background
        import threading
        threading.Thread(
            target=generate_repo_summary,
            args=(repo_name, index),
            daemon=True
        ).start()

        return {"success": True, "repo_name": repo_name}
    except Exception as e:
        return {"success": False, "error": str(e)}


class ReindexRequest(BaseModel):
    repo: str


@app.post("/reindex")
def reindex(req: ReindexRequest):
    """Force re-index a repo (useful after manual file changes)."""
    repo_path = os.path.join(BASE_REPO_PATH, req.repo)
    if not os.path.exists(repo_path):
        return {"success": False, "error": "repo not found"}
    index = build_index(repo_path, req.repo)
    return {"success": True, "files_indexed": len(index["files"])}


@app.get("/index-status/{repo_name}")
def index_status(repo_name: str):
    """Check whether a repo has a cached index."""
    from repo_indexer import load_index
    index = load_index(repo_name)
    if index is None:
        return {"indexed": False}
    return {
        "indexed": True,
        "files": len(index["files"]),
        "indexed_at": index.get("indexed_at"),
        "has_summary": bool(index.get("summary"))
    }


@app.get("/repos")
def list_repos():
    if not os.path.exists(BASE_REPO_PATH):
        return {"repos": []}

    repos = [
        d for d in os.listdir(BASE_REPO_PATH)
        if os.path.isdir(os.path.join(BASE_REPO_PATH, d))
    ]

    return {"repos": repos}


@app.post("/chat")
async def chat(req: ChatRequest):
    import asyncio

    async def generate():
        repo_path = os.path.join(BASE_REPO_PATH, req.repo)

        # ❌ Repo not found
        if not os.path.exists(repo_path):
            yield f"data: {json.dumps({'type': 'error', 'message': 'Repository not found'})}\n\n"
            return

        # =========================
        # STEP 1: LOAD INDEX
        # =========================
        yield f"data: {json.dumps({'type': 'status', 'message': 'Loading repository index...'})}\n\n"
        await asyncio.sleep(0.05)

        index = load_index(req.repo)

        # If no index exists yet (e.g. repo was cloned before this feature),
        # build it on the fly now
        if index is None:
            yield f"data: {json.dumps({'type': 'status', 'message': 'Building index for the first time...'})}\n\n"
            await asyncio.sleep(0.05)
            index = build_index(repo_path, req.repo)

        # =========================
        # STEP 2: SELECT FILES FROM INDEX
        # =========================
        relevant_files = get_files_from_index(index, req.question)

        if not relevant_files:
            yield f"data: {json.dumps({'type': 'error', 'message': 'No relevant files found'})}\n\n"
            return

        file_names = [path for path, _ in relevant_files]
        yield f"data: {json.dumps({'type': 'files_selected', 'files': file_names})}\n\n"

        # =========================
        # STEP 3: BUILD CONTEXT
        # =========================
        question_lower = req.question.lower()
        is_overview = any(word in question_lower for word in [
            'what is', 'what does', 'overview', 'about', 'explain',
            'describe', 'purpose', 'project', 'what are'
        ])

        code_context = ""

        # For overview questions, prepend the cached summary if available
        if is_overview and index.get("summary"):
            code_context += f"### PROJECT SUMMARY (pre-analyzed)\n{index['summary']}\n\n"

        for rel_path, content in relevant_files:
            code_context += f"### FILE: {rel_path}\n```\n{content}\n```\n\n"

        # =========================
        # STEP 4: GENERATE ANSWER
        # =========================
        yield f"data: {json.dumps({'type': 'status', 'message': 'Generating answer...'})}\n\n"
        await asyncio.sleep(0.05)

        is_flow = any(word in question_lower for word in ['flow', 'how does', 'how do', 'process', 'work', 'step'])

        if is_overview:
            style_hint = (
                "Give a clear, thorough overview of what this project does, who it's for, "
                "and its main features. Base your answer on the actual source code — "
                "routes, components, models — not just the README. "
                "Write in plain English paragraphs. Mention key technologies naturally."
            )
        elif is_flow:
            style_hint = (
                "Explain the process step by step. Reference the relevant files and functions "
                "at each stage. Be concrete and sequential."
            )
        else:
            style_hint = (
                "Answer directly and concisely. Reference specific files or functions where relevant. "
                "Use code snippets if they help clarify."
            )

        final_prompt = f"""Here are the source files from the repository:

{code_context}

Question: {req.question}

{style_hint}"""

        full_answer = ""

        try:
            for chunk in ask_ollama_stream(final_prompt):
                if chunk:
                    full_answer += chunk
                    yield f"data: {json.dumps({'type': 'answer_chunk', 'chunk': chunk})}\n\n"

        except Exception:
            full_answer = ask_ollama(final_prompt)
            yield f"data: {json.dumps({'type': 'answer_chunk', 'chunk': full_answer})}\n\n"

        # =========================
        # FINAL RESPONSE
        # =========================
        yield f"data: {json.dumps({
            'type': 'answer_complete',
            'answer': full_answer,
            'files_used': file_names
        })}\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")