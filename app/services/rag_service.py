from typing import List, Tuple
from app.services.chroma_connection import get_collection

def retrieve(query: str, where: dict | None = None, top_k: int = 6) -> List[Tuple[str, float]]:
    coll = get_collection()
    res = coll.query(query_texts=[query], n_results=top_k, where=where or {})
    docs = res.get("documents", [[]])[0]
    scores = res.get("distances", [[]])[0] or [0.0]*len(docs)
    return list(zip(docs, scores))
