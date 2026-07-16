import json
from typing import List, Dict, Any
import hashlib

class DocumentIntelligenceTool:
    @staticmethod
    def search_filings(query: str, ticker: str = None, k: int = 3) -> str:
        """
        Uses ChromaDB to search for recent SEBI filings, earnings transcripts, or reports.
        """
        from memory.chroma_store import vector_store
        try:
            col = vector_store.get_filings_collection()
            where = {"ticker": ticker} if ticker else None
            results = col.query(query_texts=[query], n_results=k, where=where)
            
            if not results.get('documents') or not results['documents'][0]:
                return "No relevant filings found."
                
            docs = results['documents'][0]
            metas = results['metadatas'][0]
            
            response = ""
            for i, (doc, meta) in enumerate(zip(docs, metas)):
                source = meta.get("source", "Unknown")
                response += f"--- Match {i+1} (Source: {source}) ---\n{doc}\n\n"
                
            return response
        except Exception as e:
            return f"Error during RAG search: {str(e)}"
            
    @staticmethod
    def ingest_document(text: str, ticker: str, source_name: str):
        """
        Ingests a document into the ChromaDB vector store using simple chunking.
        """
        from memory.chroma_store import vector_store
        try:
            col = vector_store.get_filings_collection()
            
            # Simple chunking (1000 chars)
            chunks = [text[i:i+1000] for i in range(0, len(text), 1000)]
            if not chunks:
                return "No text to ingest."
                
            docs = []
            metas = []
            ids = []
            for i, chunk in enumerate(chunks):
                if chunk.strip():
                    docs.append(chunk)
                    metas.append({"ticker": ticker, "source": source_name})
                    chunk_hash = hashlib.md5(chunk.encode()).hexdigest()
                    ids.append(f"{ticker}_{i}_{chunk_hash}")
                
            if docs:
                col.add(documents=docs, metadatas=metas, ids=ids)
            return f"Successfully ingested {source_name} for {ticker}."
        except Exception as e:
            return f"Error during ingestion: {str(e)}"
