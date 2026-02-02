import os
import json
import faiss
import numpy as np

from semantic.embedder import embed_texts


def semantic_search(repo_id: str, query: str, top_k: int = 5):
    base = f"storage/index/{repo_id}"

    index_path = os.path.join(base, "semantic.faiss")
    meta_path = os.path.join(base, "semantic_meta.json")

    if not os.path.exists(index_path):
        raise RuntimeError("Semantic index not found. Run Phase 4.")

    index = faiss.read_index(index_path)

    with open(meta_path, "r", encoding="utf-8") as f:
        meta = json.load(f)

    q_vec = embed_texts([query])

    if q_vec.ndim != 2:
        return []

    _, indices = index.search(q_vec, top_k)

    results = []
    for idx in indices[0]:
        if idx < len(meta):
            results.append(meta[idx])

    return results
