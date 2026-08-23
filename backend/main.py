from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import os
import json
import re

from repo_utils import clone_repo
from ollama_utils import ask_ollama, ask_ollama_stream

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
        return {"success": True, "repo_name": repo_name}
    except Exception as e:
        return {"success": False, "error": str(e)}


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
        # STEP 1: FILE SELECTION
        # =========================
        yield f"data: {json.dumps({'type': 'status', 'message': 'Finding relevant files...'})}\n\n"
        await asyncio.sleep(0.1)

        files = find_candidate_files(repo_path, req.question)

        if not files:
            yield f"data: {json.dumps({'type': 'error', 'message': 'No relevant files found'})}\n\n"
            return

        yield f"data: {json.dumps({'type': 'files_selected', 'files': files})}\n\n"

        # =========================
        # STEP 2: READ FILES
        # =========================
        code_context = ""
        MAX_FILE_CHARS = 6000   # Was 15000 — keeps context tight and fast
        MAX_TOTAL_CHARS = 30000 # Hard cap on total context sent to model
        
        # Prioritize smaller files first to get more coverage
        file_sizes = []
        for file in files:
            full_path = os.path.join(repo_path, file)
            try:
                size = os.path.getsize(full_path)
                file_sizes.append((size, file))
            except:
                file_sizes.append((float('inf'), file))
        
        # Sort: smaller files first, then larger ones
        file_sizes.sort()
        sorted_files = [f for _, f in file_sizes]

        for file in sorted_files:
            # Stop adding files once we've hit the total context cap
            if len(code_context) >= MAX_TOTAL_CHARS:
                break

            yield f"data: {json.dumps({'type': 'reading_file', 'file': file})}\n\n"
            await asyncio.sleep(0.05)

            full_path = os.path.join(repo_path, file)

            try:
                with open(full_path, "r", encoding="utf-8") as f:
                    content = f.read()[:MAX_FILE_CHARS]

                code_context += f"### FILE: {file}\n```\n{content}\n```\n\n"
            except Exception as e:
                code_context += f"### FILE: {file}\n(Error reading: {str(e)})\n\n"

        # =========================
        # STEP 3: GENERATE ANSWER
        # =========================
        yield f"data: {json.dumps({'type': 'status', 'message': 'Generating answer...'})}\n\n"
        await asyncio.sleep(0.1)

        question_lower = req.question.lower()
        is_overview = any(word in question_lower for word in ['what is', 'overview', 'about', 'explain', 'describe', 'purpose'])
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
            # fallback
            full_answer = ask_ollama(final_prompt)
            yield f"data: {json.dumps({'type': 'answer_chunk', 'chunk': full_answer})}\n\n"

        # =========================
        # FINAL RESPONSE
        # =========================
        yield f"data: {json.dumps({
            'type': 'answer_complete',
            'answer': full_answer,
            'files_used': files
        })}\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")