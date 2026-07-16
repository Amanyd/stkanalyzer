import os
import chromadb
from chromadb.config import Settings

# Initialize ChromaDB in a persistent local directory
CHROMA_PERSIST_DIR = os.path.join(os.path.dirname(__file__), "chroma_db")

class VectorStore:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(VectorStore, cls).__new__(cls)
            cls._instance.client = chromadb.PersistentClient(
                path=CHROMA_PERSIST_DIR,
                settings=Settings(anonymized_telemetry=False)
            )
            # Create collections for different document types
            cls._instance.filings_collection = cls._instance.client.get_or_create_collection(
                name="filings",
                metadata={"hnsw:space": "cosine"}
            )
            cls._instance.reports_collection = cls._instance.client.get_or_create_collection(
                name="historical_reports",
                metadata={"hnsw:space": "cosine"}
            )
        return cls._instance

    @classmethod
    def get_filings_collection(cls):
        return cls().filings_collection

    @classmethod
    def get_reports_collection(cls):
        return cls().reports_collection

# Expose a global instance
vector_store = VectorStore()
