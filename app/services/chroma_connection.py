import chromadb
from app.core.config import settings

_client = None
_collection = None

def get_chroma_client():
    global _client
    if _client is None:
        _client = chromadb.CloudClient(
            api_key=settings.CHROMA_API_KEY,
            tenant=settings.CHROMA_TENANT,
            database=settings.CHROMA_DATABASE,
        )
    return _client

def get_collection():
    global _collection
    if _collection is None:
        _collection = get_chroma_client().get_or_create_collection(
            name=settings.RAG_COLLECTION,
            metadata={"hnsw:space": "cosine"},
        )
    return _collection
