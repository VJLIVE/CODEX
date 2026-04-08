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
def find_candidate_files(repo_path, question, max_files=15):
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
        MAX_FILE_CHARS = 15000  # Increased for deeper analysis
        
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
            yield f"data: {json.dumps({'type': 'reading_file', 'file': file})}\n\n"
            await asyncio.sleep(0.05)

            full_path = os.path.join(repo_path, file)

            try:
                with open(full_path, "r", encoding="utf-8") as f:
                    content = f.read()[:MAX_FILE_CHARS]
                    
                    # For package.json and similar, include full content
                    if file.lower() in ['package.json', 'requirements.txt', 'composer.json']:
                        content = f.read()

                    code_context += f"""
### FILE: {file}
```
{content}
```
"""
            except Exception as e:
                code_context += f"\n### FILE: {file}\n(Error reading: {str(e)})\n"

        # =========================
        # STEP 3: GENERATE ANSWER
        # =========================
        yield f"data: {json.dumps({'type': 'status', 'message': 'Generating answer...'})}\n\n"
        await asyncio.sleep(0.1)

        # Determine question type for adaptive response
        question_lower = req.question.lower()
        is_overview = any(word in question_lower for word in ['what is', 'overview', 'about', 'explain project', 'describe project'])
        is_flow = any(word in question_lower for word in ['flow', 'how does', 'process', 'work', 'step'])
        is_specific = any(word in question_lower for word in ['database', 'which', 'what database', 'what framework', 'what library'])
        
        if is_overview:
            response_instruction = """Provide a comprehensive, easy-to-understand overview:

CRITICAL: If the README is generic (just talks about Vue, React, build tools, etc.), you MUST look at the actual source code to understand what this specific project does.

FOCUS ON:
- What does THIS SPECIFIC application do? (not just "it's a Vue app" - what's the actual purpose?)
- What problem does it solve? (in simple terms)
- Who is it for? (target users)
- What can users do with it? (main features explained simply)
- How does it work at a high level? (user journey, not technical details)
- What makes it special or unique?

MENTION BRIEFLY:
- Key technologies (just names, no deep technical details)
- Architecture (only if it helps understand the project better)

WRITING STYLE:
- Write as if explaining to someone who isn't a developer
- Use descriptive, engaging language
- Focus on the "why" and "what" more than the "how"
- Keep technical jargon minimal
- Make it interesting and clear
- If you can't find specific functionality in the code, say so honestly

Be detailed and thorough, but prioritize clarity over technical depth."""
        elif is_flow:
            response_instruction = """Explain the flow step-by-step:
- Break down the process into clear steps
- Explain what happens at each stage
- Mention which components/files are involved
Be clear and sequential."""
        elif is_specific:
            response_instruction = """Answer the specific question directly:
- Give a concise, focused answer (1-3 sentences)
- Mention the specific technology/tool found
- Reference which file(s) show this
Be brief and precise."""
        else:
            response_instruction = """Answer the question naturally:
- Focus on what was asked
- Be as detailed or brief as the question requires
- Mention relevant files and code
Be helpful and clear."""
        
        final_prompt = f"""You are analyzing a code repository to help people understand it. Answer the question based on ALL the provided code files.

QUESTION:
{req.question}

CODE FILES:
{code_context}

ANALYSIS INSTRUCTIONS:
1. Read through ALL provided files carefully
2. Start with README to get initial context
3. If README is generic or lacks specific project details:
   - Look at the actual source code files (src/, app/, pages/, routes/, api/)
   - Check what the application actually does by reading main files, routes, components
   - Understand the real functionality from the code, not just the setup
4. Look for:
   - README files for project description and purpose
   - Package.json or requirements.txt for technologies used
   - Main application files (main.py, app.ts, index.js, page.tsx) to understand core functionality
   - API routes and endpoints to see what features exist
   - Components and pages to understand the UI and user interactions
   - Imports and dependencies (mongoose, mongodb, prisma, sequelize, etc.)
   - Configuration files (.env references, config files)
   - Model/Schema definitions (User, Product, etc.)
   - Database connection strings or setup
   - Smart contracts or blockchain code if present
5. Cross-reference information across multiple files
6. Understand the big picture: What does this app actually DO for users?

RESPONSE INSTRUCTIONS:
{response_instruction}

FORMATTING RULES:
- Write naturally in plain, professional English
- Do NOT use labels like "YES:", "NO:", "Confidence:", "Answer:", "Main Purpose:", "Key Technologies:"
- Do NOT use childish analogies or oversimplified examples
- Write in flowing paragraphs, not bullet-point lists (unless listing features)
- Be specific about file names only when it adds value
- If you find multiple technologies (e.g., MongoDB + Algorand), weave them naturally into your explanation
- For overview questions: Focus on what the project does and why it matters, not just listing technologies

Your answer:"""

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