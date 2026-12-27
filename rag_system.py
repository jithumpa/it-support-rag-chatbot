"""
RAG System with ChromaDB and AWS Bedrock Embeddings
Implements proper vector-based RAG with Titan embeddings via Bedrock
"""

import os
import logging
import json
from typing import List, Dict, Any, Optional
from pathlib import Path
from dotenv import load_dotenv

try:
    import chromadb
    from chromadb.config import Settings
except ImportError:
    chromadb = None
    Settings = None

try:
    import boto3
    from botocore.exceptions import ClientError
except ImportError:
    boto3 = None
    ClientError = None

load_dotenv()

logger = logging.getLogger(__name__)


class BedrocEmbeddingsProvider:
    """Provides embeddings via AWS Bedrock Titan model"""
    
    def __init__(self):
        """Initialize Bedrock embeddings client"""
        self.model_id = "amazon.titan-embed-text-v1"
        self.client = None
        self.use_mock = False
        
        if boto3:
            try:
                self.client = boto3.client(
                    "bedrock-runtime",
                    region_name=os.getenv("AWS_REGION", "us-east-1")
                )
                logger.info("✅ Bedrock embeddings client initialized")
            except ClientError as e:
                logger.warning(f"⚠️ Could not initialize Bedrock embeddings: {e}")
                self.use_mock = True
                logger.info("📋 Using mock embeddings")
        else:
            logger.warning("⚠️ boto3 not installed, using mock embeddings")
            self.use_mock = True
    
    def embed(self, text: str) -> List[float]:
        """
        Get embedding for text via Bedrock Titan
        
        Args:
            text: Text to embed
            
        Returns:
            Embedding vector
        """
        if self.use_mock or not self.client:
            # Mock embedding (hash-based deterministic)
            import hashlib
            hash_val = hashlib.md5(text.encode()).hexdigest()
            # Convert to 1536-dimensional vector (Titan standard)
            embedding = []
            for i in range(1536):
                # Use different parts of hash for different dimensions
                byte_val = int(hash_val[(i*2) % len(hash_val):(i*2+2) % len(hash_val) or len(hash_val)], 16) if i*2 < len(hash_val) else 0
                embedding.append((byte_val / 255.0) - 0.5)
            return embedding
        
        try:
            response = self.client.invoke_model(
                modelId=self.model_id,
                contentType="application/json",
                body=json.dumps({
                    "inputText": text
                })
            )
            
            result = json.loads(response["body"].read())
            embedding = result.get("embedding", [])
            logger.debug(f"✅ Generated embedding for text: {text[:50]}...")
            return embedding
            
        except Exception as e:
            logger.warning(f"⚠️ Error generating embedding: {e}, using mock")
            return self.embed(text)  # Fallback to mock


class RAGSystem:
    """RAG system using ChromaDB with Bedrock Titan embeddings"""
    
    def __init__(self, collection_name: str = "it_support_kb", db_path: str = "./chromadb_data"):
        """
        Initialize RAG system with ChromaDB and embeddings
        
        Args:
            collection_name: Name of the collection
            db_path: Path to chromadb storage
        """
        self.db_path = db_path
        self.collection_name = collection_name
        self.embeddings_provider = BedrocEmbeddingsProvider()
        
        # Create directory if it doesn't exist
        Path(db_path).mkdir(parents=True, exist_ok=True)
        
        # Initialize ChromaDB
        if chromadb:
            try:
                # Use persistent storage
                self.client = chromadb.PersistentClient(path=db_path)
                self.collection = self.client.get_or_create_collection(
                    name=collection_name,
                    metadata={"hnsw:space": "cosine"}
                )
                logger.info(f"✅ ChromaDB initialized with persistent storage at {db_path}")
                logger.info(f"✅ Using Bedrock Titan embeddings")
            except Exception as e:
                logger.warning(f"⚠️ Could not initialize ChromaDB: {e}")
                self.client = None
                self.collection = None
        else:
            logger.warning("⚠️ chromadb not installed")
            self.client = None
            self.collection = None
        
        self.fallback_documents: List[Dict[str, Any]] = []
    
    def ingest_documents(self, documents: List[Dict[str, str]]) -> Dict[str, Any]:
        """
        Ingest documents into ChromaDB with embeddings
        
        Args:
            documents: List of dicts with 'id', 'content', 'metadata', 'source'
            
        Returns:
            Ingestion summary
        """
        if not self.collection:
            logger.warning("⚠️ ChromaDB collection not available, storing in fallback")
            self.fallback_documents.extend(documents)
            return {
                "status": "warning",
                "message": "Using fallback storage",
                "documents_added": len(documents)
            }
        
        try:
            ids = []
            embeddings = []
            metadatas = []
            documents_text = []
            
            for doc in documents:
                doc_id = doc.get("id", f"doc_{len(ids)}")
                content = doc.get("content", "")
                metadata = doc.get("metadata", {})
                source = doc.get("source", "unknown")
                
                if not content:
                    continue
                
                # Add source to metadata
                metadata["source"] = source
                
                # Generate embedding
                embedding = self.embeddings_provider.embed(content)
                
                ids.append(doc_id)
                embeddings.append(embedding)
                metadatas.append(metadata)
                documents_text.append(content)
            
            # Add to ChromaDB
            if ids:
                self.collection.add(
                    ids=ids,
                    embeddings=embeddings,
                    documents=documents_text,
                    metadatas=metadatas
                )
                logger.info(f"✅ Ingested {len(ids)} documents into ChromaDB")
                
                return {
                    "status": "success",
                    "documents_added": len(ids),
                    "collection": self.collection_name
                }
            else:
                return {
                    "status": "warning",
                    "message": "No valid documents to ingest",
                    "documents_added": 0
                }
        
        except Exception as e:
            logger.error(f"❌ Error ingesting documents: {str(e)}")
            return {"status": "error", "message": str(e)}
    
    def ingest_from_file(self, file_path: str, chunk_size: int = 500) -> Dict[str, Any]:
        """
        Ingest documents from a text file, chunked and embedded
        
        Args:
            file_path: Path to the text file
            chunk_size: Size of text chunks
            
        Returns:
            Ingestion summary
        """
        try:
            if not os.path.exists(file_path):
                return {"status": "error", "message": f"File not found: {file_path}"}
            
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()
            
            # Split into chunks
            chunks = []
            words = content.split()
            current_chunk = []
            current_size = 0
            
            for word in words:
                current_chunk.append(word)
                current_size += len(word) + 1
                
                if current_size >= chunk_size:
                    chunk_text = " ".join(current_chunk)
                    chunks.append({
                        "id": f"chunk_{len(chunks)}",
                        "content": chunk_text,
                        "metadata": {
                            "source_file": Path(file_path).name,
                            "chunk_index": len(chunks)
                        },
                        "source": Path(file_path).name
                    })
                    current_chunk = []
                    current_size = 0
            
            # Add remaining words
            if current_chunk:
                chunk_text = " ".join(current_chunk)
                chunks.append({
                    "id": f"chunk_{len(chunks)}",
                    "content": chunk_text,
                    "metadata": {
                        "source_file": Path(file_path).name,
                        "chunk_index": len(chunks)
                    },
                    "source": Path(file_path).name
                })
            
            logger.info(f"✅ Created {len(chunks)} chunks from {file_path}")
            return self.ingest_documents(chunks)
        
        except Exception as e:
            logger.error(f"❌ Error ingesting from file: {str(e)}")
            return {"status": "error", "message": str(e)}
    
    def search(
        self,
        query: str,
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Search knowledge base with vector embeddings
        
        Args:
            query: Search query
            top_k: Number of results
            
        Returns:
            List of relevant documents with metadata
        """
        if not self.collection:
            # Fallback: keyword search
            logger.warning("⚠️ Using fallback keyword search")
            return self._keyword_search_fallback(query, top_k)
        
        try:
            # Generate query embedding
            query_embedding = self.embeddings_provider.embed(query)
            
            # Search ChromaDB
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k
            )
            
            if not results or not results.get("documents"):
                logger.info(f"ℹ️ No results found for query: {query}")
                return []
            
            # Format results
            formatted_results = []
            for i, doc in enumerate(results["documents"][0]):
                result = {
                    "content": doc,
                    "source": results["metadatas"][0][i].get("source", "unknown"),
                    "metadata": results["metadatas"][0][i],
                    "distance": results["distances"][0][i] if "distances" in results else None
                }
                formatted_results.append(result)
            
            logger.info(f"✅ Retrieved {len(formatted_results)} results for query: {query}")
            return formatted_results
        
        except Exception as e:
            logger.error(f"❌ Search error: {str(e)}")
            return self._keyword_search_fallback(query, top_k)
    
    def _keyword_search_fallback(self, query: str, top_k: int) -> List[Dict[str, Any]]:
        """Fallback keyword search when ChromaDB is unavailable"""
        try:
            query_lower = query.lower()
            scored_docs = []
            
            for doc in self.fallback_documents:
                content_lower = doc.get("content", "").lower()
                # Count keyword matches
                keywords = query_lower.split()
                matches = sum(1 for kw in keywords if kw in content_lower)
                
                if matches > 0:
                    score = matches / max(len(keywords), 1)
                    scored_docs.append((doc, score))
            
            # Sort by score
            scored_docs.sort(key=lambda x: x[1], reverse=True)
            
            # Format results
            formatted_results = []
            for doc, score in scored_docs[:top_k]:
                formatted_results.append({
                    "content": doc.get("content", ""),
                    "source": doc.get("source", "unknown"),
                    "metadata": doc.get("metadata", {}),
                    "distance": 1.0 - score
                })
            
            return formatted_results
        
        except Exception as e:
            logger.error(f"❌ Fallback search error: {str(e)}")
            return []
    
    def search_with_citations(
        self,
        query: str,
        top_k: int = 5
    ) -> Dict[str, Any]:
        """
        Search with detailed citations
        
        Args:
            query: Search query
            top_k: Number of results
            
        Returns:
            Results with citations
        """
        results = self.search(query, top_k=top_k)
        
        citations = []
        for i, result in enumerate(results, 1):
            citations.append({
                "index": i,
                "source": result.get("source", "unknown"),
                "excerpt": result.get("content", "")[:200] + "..."
            })
        
        return {
            "query": query,
            "results": results,
            "citations": citations,
            "count": len(results)
        }

