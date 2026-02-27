from langchain_chroma import Chroma
from app.rag.ingest import get_embedding_function, VECTOR_STORE_PATH
import os

# Singleton cache
_embedding_function = None
_db_instance = None

def get_cached_embedding_function():
    global _embedding_function
    if _embedding_function is None:
        print("Loading Embedding Function (lazy init)...")
        _embedding_function = get_embedding_function()
    return _embedding_function

def get_db_instance():
    global _db_instance
    if _db_instance is None:
        if not os.path.exists(VECTOR_STORE_PATH):
             # Try to handle empty state gracefully?
             pass
        _db_instance = Chroma(
            persist_directory=VECTOR_STORE_PATH,
            embedding_function=get_cached_embedding_function()
        )
    return _db_instance


def query_vector_store(query, k=3):
    """
    Queries the ChromaDB vector store for relevant documents.
    Uses cached DB instance for performance.
    """
    try:
        db = get_db_instance()
        # db could be None if initialization failed seriously, but usually Chroma creates dir
        results = db.similarity_search(query, k=k)
        return [doc.page_content for doc in results]
    except Exception as e:
        print(f"Error querying vector store: {e}")
        return []

def init_rag_system():
    """Explicitly initialize the RAG system (load models)."""
    try:
        print("Initializing RAG system (Warmup)...")
        get_cached_embedding_function()
        get_db_instance()
        print("RAG system initialized successfully.")
    except Exception as e:
        print(f"WARNING: RAG system initialization failed: {e}")
