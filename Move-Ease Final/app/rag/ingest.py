import os
import shutil
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma

# Global ChromaDB client/collection
VECTOR_STORE_PATH = "chroma_db"

def get_embedding_function():
    return HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

def clear_vector_store():
    """Delete all data from ChromaDB using ChromaDB's own delete method."""
    try:
        # Try to use ChromaDB's built-in clear method first
        if os.path.exists(VECTOR_STORE_PATH):
            try:
                # Create a ChromaDB instance and delete all documents
                embedding_function = get_embedding_function()
                db = Chroma(persist_directory=VECTOR_STORE_PATH, embedding_function=embedding_function)
                db.delete_collection()
                return "Vector store cleared using ChromaDB delete."
            except:
                # Fallback to file system deletion
                import time
                import gc
                gc.collect()
                time.sleep(1)
                
                try:
                    shutil.rmtree(VECTOR_STORE_PATH)
                    return "Vector store cleared using file deletion."
                except:
                    return "Vector store files locked. Please restart application to fully clear."
        return "Vector store already empty."
    except Exception as e:
        return f"Error clearing vector store: {str(e)}"

def clear_uploads(uploads_path="uploads"):
    """Delete only PDF files from uploads folder."""
    if os.path.exists(uploads_path):
        pdf_count = 0
        for file in os.listdir(uploads_path):
            if file.lower().endswith('.pdf') or file.lower().endswith('.txt'):
                file_path = os.path.join(uploads_path, file)
                if os.path.isfile(file_path):
                    os.remove(file_path)
                    pdf_count += 1
        return f"Deleted {pdf_count} files from {uploads_path}."
    return f"Uploads folder {uploads_path} not found."

def clear_all_uploads():
    """Clear both upload folders."""
    results = []
    # Clear root uploads folder
    results.append(clear_uploads("uploads"))
    # Clear static uploads folder  
    results.append(clear_uploads("app/static/uploads"))
    return " ".join(results)

def replace_all_documents(file_paths):
    """Complete replacement: clear everything and add new documents."""
    # First, clear vector store and ingest new documents (before clearing folders)
    ingest_result = ingest_documents(file_paths, replace_existing=True)
    return f"Vector store cleared and documents ingested. {ingest_result}"

def ingest_documents(file_paths, replace_existing=False):
    """
    Ingests a list of PDF/Text files into the ChromaDB vector store.
    If replace_existing=True, clears existing data first.
    """
    if replace_existing:
        clear_vector_store()
    documents = []
    for path in file_paths:
        if os.path.exists(path):
            if path.endswith('.pdf'):
                loader = PyPDFLoader(path)
                documents.extend(loader.load())
            elif path.endswith('.txt') or path.endswith('.md'):
                from langchain_community.document_loaders import TextLoader
                loader = TextLoader(path)
                documents.extend(loader.load())
        else:
            print(f"File not found: {path}")

    if not documents:
        return "No documents to ingest."

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200
    )
    chunks = text_splitter.split_documents(documents)

    embedding_function = get_embedding_function()
    
    # Initialize ChromaDB
    db = Chroma.from_documents(
        documents=chunks,
        embedding=embedding_function,
        persist_directory=VECTOR_STORE_PATH
    )
    
    return f"Successfully ingested {len(chunks)} chunks from {len(file_paths)} files."
