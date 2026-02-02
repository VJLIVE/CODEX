EXCLUDE_DIRS = {
    "node_modules", ".git", "dist", "build",
    "__pycache__", ".next", ".venv"
}

EXCLUDE_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".gif", ".zip",
    ".exe", ".bin", ".pdf"
}

def should_include(path: str) -> bool:
    parts = path.split("/")
    if any(p in EXCLUDE_DIRS for p in parts):
        return False
    if "." in path and path[path.rfind("."):] in EXCLUDE_EXTENSIONS:
        return False
    return True
