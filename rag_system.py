"""RAG System with ChromaDB"""
import os, logging
from typing import List, Dict, Any
from pathlib import Path

logger = logging.getLogger(__name__)

class RAGSystem:
    def __init__(self, collection_name="it_support_kb", db_path="./chromadb_data"):
        self.db_path = db_path
        self.collection_name = collection_name
        Path(db_path).mkdir(parents=True, exist_ok=True)
        
        try:
            import chromadb
            self.client = chromadb.Client()
            self.collection = self.client.get_or_create_collection(name=collection_name)
            logger.info(f"✅ RAG system initialized: {collection_name}")
        except Exception as e:
            logger.warning(f"⚠️ ChromaDB init: {e}, using memory-only mode")
            self.collection = None
    
    def ingest_documents(self, documents: List[Dict]):
        if not self.collection:
            return {"status": "warning", "message": "ChromaDB not available"}
        
        try:
            ids = [doc.get("id", f"doc_{i}") for i, doc in enumerate(documents)]
            docs = [doc.get("content", "") for doc in documents]
            self.collection.add(ids=ids, documents=docs)
            logger.info(f"✅ Ingested {len(documents)} documents")
            return {"status": "success", "documents_added": len(documents)}
        except Exception as e:
            return {"status": "error", "message": str(e)}
    
    def ingest_from_file(self, file_path: str, chunk_size=500):
        try:
            if not os.path.exists(file_path):
                return {"status": "error", "message": f"File not found: {file_path}"}
            
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()
            
            chunks = [{"id": f"chunk_{i//chunk_size}", "content": content[i:i+chunk_size]} 
                     for i in range(0, len(content), chunk_size)]
            
            return self.ingest_documents(chunks)
        except Exception as e:
            return {"status": "error", "message": str(e)}
    
    def retrieve(self, query: str, top_k=5, include_distance=False):
        if not self.collection:
            return []
        
        try:
            results = self.collection.query(query_texts=[query], n_results=top_k)
            if not results.get("documents"):
                return []
            
            formatted = []
            for i, doc in enumerate(results["documents"][0]):
                result = {"content": doc, "metadata": results["metadatas"][0][i] if results.get("metadatas") else {}}
                if include_distance and results.get("distances"):
                    result["distance"] = results["distances"][0][i]
                formatted.append(result)
            
            return formatted
        except Exception as e:
            logger.error(f"Retrieval error: {str(e)}")
            return []
    
    def get_collection_stats(self):
        try:
            count = self.collection.count() if self.collection else 0
            return {"collection": self.collection_name, "total_documents": count}
        except:
            return {"collection": self.collection_name, "total_documents": 0}

def get_rag_system():
    return RAGSystem()
