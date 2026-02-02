import requests
import zipfile
import io
import os

def download_and_extract_repo(repo_url: str, base_dir: str):
    owner, repo = repo_url.rstrip("/").split("/")[-2:]
    zip_url = f"https://github.com/{owner}/{repo}/archive/refs/heads/main.zip"

    response = requests.get(zip_url, stream=True)
    response.raise_for_status()

    with zipfile.ZipFile(io.BytesIO(response.content)) as zip_ref:
        zip_ref.extractall(base_dir)

    # GitHub wraps files in repo-branch folder
    extracted_root = os.path.join(base_dir, os.listdir(base_dir)[0])
    return extracted_root
