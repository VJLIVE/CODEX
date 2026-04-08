import os
import subprocess
import re
import json
import hashlib

IGNORE_DIRS = {"node_modules", ".next", ".git", "venv", "env", ".venv", 
               ".idea", ".vscode", "__pycache__", ".pytest_cache"}
CACHE_DIR = "./tree_cache"


def clone_repo(github_url, base_path):
    """Clone a GitHub repository and return the repo name"""
    # Extract repo name from URL
    # Supports: https://github.com/user/repo or https://github.com/user/repo.git
    match = re.search(r'github\.com[:/]([^/]+)/([^/\.]+)', github_url)
    
    if not match:
        raise ValueError("Invalid GitHub URL")
    
    repo_name = match.group(2)
    repo_path = os.path.join(base_path, repo_name)
    
    # Create base directory if it doesn't exist
    os.makedirs(base_path, exist_ok=True)
    
    # Remove existing repo if it exists
    if os.path.exists(repo_path):
        import shutil
        shutil.rmtree(repo_path)
    
    # Clone the repository
    subprocess.run(
        ["git", "clone", github_url, repo_path],
        check=True,
        capture_output=True
    )
    
    return repo_name

def generate_tree(root):
    """Generate directory tree with caching"""
    # Create cache directory if it doesn't exist
    os.makedirs(CACHE_DIR, exist_ok=True)
    
    # Generate cache key from repo path
    cache_key = hashlib.md5(root.encode()).hexdigest()
    cache_file = os.path.join(CACHE_DIR, f"{cache_key}.json")
    
    # Check if cache exists and is fresh
    if os.path.exists(cache_file):
        try:
            with open(cache_file, "r", encoding="utf-8") as f:
                cached_data = json.load(f)
                return cached_data["tree"]
        except:
            pass
    
    # Generate tree
    tree = []
    file_list = []

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in IGNORE_DIRS]

        level = dirpath.replace(root, "").count(os.sep)
        indent = "  " * level
        tree.append(f"{indent}{os.path.basename(dirpath)}/")

        subindent = "  " * (level + 1)
        for f in filenames:
            tree.append(f"{subindent}{f}")
            # Store relative path for file list
            rel_path = os.path.relpath(os.path.join(dirpath, f), root)
            file_list.append(rel_path)
    
    tree_str = "\n".join(tree)
    
    # Cache the result
    try:
        with open(cache_file, "w", encoding="utf-8") as f:
            json.dump({
                "tree": tree_str,
                "files": file_list,
                "repo_path": root
            }, f)
    except:
        pass
    
    return tree_str


def read_files(repo_path, file_list):
    """Read files without filtering - let AI decide what's relevant"""
    content = ""
    
    for file in file_list:
        full_path = os.path.join(repo_path, file.strip())

        if not os.path.exists(full_path):
            continue

        try:
            with open(full_path, "r", encoding="utf-8") as f:
                file_content = f.read()
                content += f"\n\n{'='*80}\nFILE: {file}\n{'='*80}\n"
                content += file_content
        except Exception as e:
            content += f"\n\nFILE: {file}\nError reading file: {str(e)}\n"

    return content