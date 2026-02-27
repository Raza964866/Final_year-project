from app.rag.retrieve import query_vector_store

def rag_search(query):
    """RAG Search with robust error handling."""
    try:
        # Wrap in a broad try-except to prevent app crash
        try:
            results = query_vector_store(query)
            if not results:
                return "No specific details found in knowledge base."
            return "\n".join(results)
        except Exception as inner_e:
            print(f"RAG Inner Error: {inner_e}")
            return "Knowledge base is currently unreachable."
    except Exception as e:
        print(f"RAG Error: {e}")
        return "Search functionality unavailable."
