"""
repo_indexer.py

Builds a persistent index of a repository at clone time so that chat
requests can skip the file-reading step entirely.

Index structure (saved as <repo_name>.index.json in INDEX_DIR):
{
  "repo": "repo-name",
  "indexed_at": "<iso timestamp>",
  "files": {
    "relative/path.ts": {
      "content": "<first MAX_FILE_CHARS chars>",
      "size": 1234,
      "ext": ".ts"
    },
    ...
  },
  "summary": "<short AI-generated project summary or empty string>"
}
"""

import os
import json
import time
from datetime import datetime

INDEX_DIR = "./repo_indexes"

# Max chars stored per file in the index
MAX_FILE_CHARS = 6000

# Extensions we care about (skip binaries, lock files, etc.)
INCLUDE_EXTENSIONS = {
    ".py", ".ts", ".tsx", ".js", ".jsx", ".vue", ".svelte",
    ".go", ".rs", ".java", ".kt", ".swift", ".rb", ".php",
    ".c", ".cpp", ".h", ".hpp", ".cs",
    ".md", ".json", ".yaml", ".yml", ".toml", ".env.template",
    ".sql", ".graphql", ".prisma", ".proto"
}

IGNORE_DIRS = {
    "node_modules", ".next", ".git", "venv", "env", ".venv",
    ".idea", ".vscode", "__pycache__", ".pytest_cache",
    "dist", "build", "coverage", ".turbo", "out"
}

IGNORE_FILES = {
    "package-lock.json", "yarn.lock", "pnpm-lock.yaml",
    "composer.lock", "Cargo.lock", "poetry.lock"
}


def _get_index_path(repo_name: str) -> str:
    os.makedirs(INDEX_DIR, exist_ok=True)
    return os.path.join(INDEX_DIR, f"{repo_name}.index.json")


def index_exists(repo_name: str) -> bool:
    return os.path.exists(_get_index_path(repo_name))


def load_index(repo_name: str) -> dict | None:
    path = _get_index_path(repo_name)
    if not os.path.exists(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def build_index(repo_path: str, repo_name: str) -> dict:
    """
    Walk the repo, read all relevant files, save index to disk.
    Returns the index dict.
    """
    print(f"[indexer] Building index for '{repo_name}'...")
    start = time.time()

    files_data = {}

    for dirpath, dirnames, filenames in os.walk(repo_path):
        # Prune ignored directories in-place
        dirnames[:] = [d for d in dirnames if d not in IGNORE_DIRS]

        for filename in filenames:
            if filename in IGNORE_FILES:
                continue

            _, ext = os.path.splitext(filename)
            if ext.lower() not in INCLUDE_EXTENSIONS:
                continue

            full_path = os.path.join(dirpath, filename)
            rel_path = os.path.relpath(full_path, repo_path).replace("\\", "/")

            try:
                size = os.path.getsize(full_path)
                with open(full_path, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read(MAX_FILE_CHARS)

                files_data[rel_path] = {
                    "content": content,
                    "size": size,
                    "ext": ext.lower()
                }
            except Exception as e:
                print(f"[indexer] Skipping {rel_path}: {e}")

    index = {
        "repo": repo_name,
        "indexed_at": datetime.utcnow().isoformat(),
        "files": files_data,
        "summary": ""   # filled in later by generate_repo_summary()
    }

    _save_index(repo_name, index)
    elapsed = time.time() - start
    print(f"[indexer] Indexed {len(files_data)} files in {elapsed:.2f}s")
    return index


def _save_index(repo_name: str, index: dict):
    path = _get_index_path(repo_name)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False)


def generate_repo_summary(repo_name: str, index: dict) -> str:
    """
    Ask Ollama for a short project summary using the most important files.
    Saves the summary back into the index on disk.
    Called once at clone time — cached forever after.
    """
    if index.get("summary"):
        return index["summary"]

    from ollama_utils import ask_ollama

    # Pick the highest-signal files for the summary prompt
    priority_files = []
    for rel_path, meta in index["files"].items():
        name = rel_path.lower()
        if any(n in name for n in ["readme", "package.json", "main.", "app.", "index.", "server."]):
            priority_files.append((rel_path, meta["content"]))

    # Fallback: just take first 6 files
    if not priority_files:
        priority_files = [(k, v["content"]) for k, v in list(index["files"].items())[:6]]

    # Cap at 5 files and 3000 chars each for the summary prompt
    context = ""
    for rel_path, content in priority_files[:5]:
        context += f"### {rel_path}\n{content[:3000]}\n\n"

    prompt = f"""Here are key files from a repository:

{context}

In 3-5 sentences, summarize: what this project does, its main technologies, and its key features. Be concise and factual."""

    print(f"[indexer] Generating repo summary for '{repo_name}'...")
    try:
        summary = ask_ollama(prompt)
        index["summary"] = summary
        _save_index(repo_name, index)
        print(f"[indexer] Summary saved.")
        return summary
    except Exception as e:
        print(f"[indexer] Summary generation failed: {e}")
        return ""


def get_files_from_index(index: dict, question: str, max_files: int = 8) -> list[tuple[str, str]]:
    """
    Score and return the most relevant (rel_path, content) pairs
    from the pre-built index for a given question.
    Returns a list of (path, content) tuples.
    """
    import re

    keywords = set(re.findall(r'\w+', question.lower()))
    question_lower = question.lower()

    # Category detection
    is_overview = any(w in question_lower for w in ['what', 'overview', 'about', 'explain', 'describe', 'purpose', 'project'])
    is_database = any(w in question_lower for w in ['database', 'db', 'mongo', 'sql', 'postgres', 'redis', 'storage', 'model', 'schema'])
    is_config   = any(w in question_lower for w in ['config', 'env', 'settings', 'setup', 'environment'])
    is_api      = any(w in question_lower for w in ['api', 'route', 'endpoint', 'request', 'response', 'http'])
    is_auth     = any(w in question_lower for w in ['auth', 'login', 'token', 'jwt', 'session', 'permission'])

    scored = []

    for rel_path, meta in index["files"].items():
        path_lower = rel_path.lower()
        filename = os.path.basename(rel_path).lower()
        score = 0

        # Always high priority
        if filename.startswith("readme"):
            score += 100
        if filename == "package.json":
            score += 90

        # Entry points
        if any(p in path_lower for p in ["src/main.", "src/app.", "src/index.",
                                          "app/page.", "app/layout.", "/main.py",
                                          "/app.py", "/index.ts", "/index.js",
                                          "/server.", "/app.ts"]):
            score += 80

        if is_overview:
            if any(p in path_lower for p in ["/api/", "/routes/", "/router/", "/controllers/"]):
                score += 70
            if any(p in path_lower for p in ["/pages/", "/views/", "/screens/", "/components/"]):
                score += 55
            if any(p in path_lower for p in ["src/", "app/", "lib/"]):
                score += 30

        if is_database:
            if any(p in path_lower for p in ["model", "schema", "db", "database",
                                              "mongo", "prisma", "entity", "migration"]):
                score += 75

        if is_api:
            if any(p in path_lower for p in ["/api/", "/routes/", "/router/",
                                              "/controllers/", "/endpoints/", "/handlers/"]):
                score += 80

        if is_auth:
            if any(p in path_lower for p in ["auth", "login", "middleware", "guard", "permission"]):
                score += 80

        if is_config:
            if any(p in filename for p in [".env", "config", "settings"]):
                score += 60

        # Keyword match against path
        score += sum(4 for kw in keywords if kw in path_lower and len(kw) > 3)

        # Code file bonus
        if meta["ext"] in {".py", ".ts", ".tsx", ".js", ".jsx", ".go", ".rs", ".java", ".vue"}:
            score += 5

        if score > 0:
            scored.append((score, rel_path))

    scored.sort(reverse=True, key=lambda x: x[0])

    result = []
    total_chars = 0
    MAX_TOTAL = 30000

    for _, rel_path in scored[:max_files * 2]:  # over-select then trim by char budget
        content = index["files"][rel_path]["content"]
        if total_chars + len(content) > MAX_TOTAL:
            break
        result.append((rel_path, content))
        total_chars += len(content)
        if len(result) >= max_files:
            break

    return result
