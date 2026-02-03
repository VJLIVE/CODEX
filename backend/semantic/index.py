import os
import json
import faiss

from semantic.embedder import embed_texts
from semantic.code_loader import load_code_snippet


def build_semantic_index(repo_id: str) -> int:
    base_index = f"storage/index/{repo_id}"
    repo_root = f"storage/repos/{repo_id}"

    symbols_path = os.path.join(base_index, "symbols.json")
    if not os.path.exists(symbols_path):
        raise RuntimeError("symbols.json not found. Run Phase 3 first.")

    with open(symbols_path, "r", encoding="utf-8") as f:
        symbols = json.load(f)

    texts = []
    meta = []

    for s in symbols:
        file_path = os.path.join(repo_root, s["file"])

        code = load_code_snippet(
            file_path=file_path,
            start_line=s["line_start"],
            end_line=s["line_end"]
        )

        if not code.strip():
            continue

        semantic_text = f"""
Symbol: {s['symbol']}
Type: {s['type']}
File: {s['file']}

Code:
{code}
""".strip()

        texts.append(semantic_text)
        meta.append({
            "symbol": s["symbol"],
            "type": s["type"],
            "file": s["file"],
            "line_start": s["line_start"],
            "line_end": s["line_end"]
        })

    if not texts:
        raise RuntimeError("No semantic chunks generated — symbol code missing.")

    vectors = embed_texts(texts)
    if vectors.ndim != 2:
        raise RuntimeError("Embedding failure — invalid vector shape.")

    dim = vectors.shape[1]
    index = faiss.IndexFlatL2(dim)
    index.add(vectors)

    os.makedirs(base_index, exist_ok=True)

    faiss.write_index(index, os.path.join(base_index, "semantic.faiss"))

    with open(os.path.join(base_index, "semantic_meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)

    return len(meta)
