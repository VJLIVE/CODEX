import hashlib

def repo_id_from_url(url: str) -> str:
    return hashlib.sha256(url.encode()).hexdigest()[:16]
