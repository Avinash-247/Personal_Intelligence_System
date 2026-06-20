"""
Avi RAG Engine
Handles 10,000+ documents with ChromaDB + LlamaIndex
Supports: PDF, DOCX, XLSX, TXT, CSV, PPTX, Images, Code files
"""

import os
import json
import hashlib
from pathlib import Path
from typing import List, Optional, Dict
import asyncio

from dotenv import load_dotenv

load_dotenv()

class AviRAG:
    def __init__(self):
        self.db_path = os.getenv("CHROMA_DB_PATH", "./data/vectordb")
        self.upload_dir = os.getenv("UPLOAD_DIR", "./data/uploads")
        self.chunk_size = int(os.getenv("CHUNK_SIZE", 1024))
        self.chunk_overlap = int(os.getenv("CHUNK_OVERLAP", 128))
        self.collection_name = "avi_documents"
        self._collection = None
        self._init_db()
        print("✅ RAG Engine ready — 10,000+ documents supported")

    def _init_db(self):
        """Initialize ChromaDB"""
        try:
            import chromadb
            from chromadb.config import Settings
            Path(self.db_path).mkdir(parents=True, exist_ok=True)
            self.client = chromadb.PersistentClient(path=self.db_path)
            self._collection = self.client.get_or_create_collection(
                name=self.collection_name,
                metadata={"hnsw:space": "cosine"}
            )
            print(f"   ChromaDB: {self._collection.count()} chunks indexed")
        except ImportError:
            print("⚠️  ChromaDB not installed. Run: pip install chromadb")
            self.client = None
            self._collection = None

    def _get_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings — uses sentence-transformers locally (free)"""
        try:
            from sentence_transformers import SentenceTransformer
            if not hasattr(self, '_embed_model'):
                self._embed_model = SentenceTransformer('all-MiniLM-L6-v2')
            embeddings = self._embed_model.encode(texts, show_progress_bar=False)
            return embeddings.tolist()
        except ImportError:
            # Fallback: simple TF-IDF-style hash embeddings (no GPU needed)
            import math
            def simple_embed(text: str) -> List[float]:
                words = text.lower().split()
                vec = [0.0] * 384
                for i, word in enumerate(words[:384]):
                    h = hash(word) % 384
                    vec[h] += 1.0 / (i + 1)
                norm = math.sqrt(sum(x*x for x in vec)) or 1
                return [x/norm for x in vec]
            return [simple_embed(t) for t in texts]

    def _read_file(self, file_path: str) -> str:
        """Extract text from any file type"""
        path = Path(file_path)
        ext = path.suffix.lower()
        text = ""

        try:
            if ext == ".pdf":
                from pypdf import PdfReader
                reader = PdfReader(file_path)
                text = "\n".join(page.extract_text() or "" for page in reader.pages)

            elif ext in [".docx", ".doc"]:
                from docx import Document
                doc = Document(file_path)
                text = "\n".join(p.text for p in doc.paragraphs)

            elif ext in [".xlsx", ".xls"]:
                import pandas as pd
                df = pd.read_excel(file_path)
                text = df.to_string()

            elif ext == ".csv":
                import pandas as pd
                df = pd.read_csv(file_path)
                text = df.to_string()

            elif ext in [".pptx", ".ppt"]:
                from pptx import Presentation
                prs = Presentation(file_path)
                for slide in prs.slides:
                    for shape in slide.shapes:
                        if hasattr(shape, "text"):
                            text += shape.text + "\n"

            elif ext in [".txt", ".md", ".rst", ".log"]:
                with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                    text = f.read()

            elif ext in [".py", ".js", ".ts", ".java", ".cpp", ".c", ".go", ".rs", ".html", ".css"]:
                with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                    text = f.read()

            elif ext == ".json":
                with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                    data = json.load(f)
                text = json.dumps(data, indent=2)

            else:
                # Try reading as text
                with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                    text = f.read()

        except Exception as e:
            text = f"[Error reading file: {e}]"

        return text.strip()

    def _chunk_text(self, text: str, source: str) -> List[Dict]:
        """Split text into overlapping chunks"""
        chunks = []
        words = text.split()
        chunk_words = self.chunk_size // 5  # approx words per chunk
        overlap_words = self.chunk_overlap // 5

        i = 0
        chunk_idx = 0
        while i < len(words):
            chunk = " ".join(words[i:i + chunk_words])
            chunk_id = hashlib.md5(f"{source}_{chunk_idx}".encode()).hexdigest()
            chunks.append({
                "id": chunk_id,
                "content": chunk,
                "source": source,
                "chunk_index": chunk_idx
            })
            i += chunk_words - overlap_words
            chunk_idx += 1

        return chunks

    async def ingest_file(self, file_path: str) -> int:
        """Index a file into ChromaDB. Returns number of chunks indexed."""
        if not self._collection:
            return 0

        path = Path(file_path)
        print(f"   Indexing: {path.name}...")

        text = self._read_file(file_path)
        if not text or len(text) < 10:
            return 0

        chunks = self._chunk_text(text, path.name)
        if not chunks:
            return 0

        # Batch process for speed
        batch_size = 100
        total = 0
        for i in range(0, len(chunks), batch_size):
            batch = chunks[i:i + batch_size]
            ids = [c["id"] for c in batch]
            texts = [c["content"] for c in batch]
            metadatas = [{"source": c["source"], "chunk_index": c["chunk_index"]} for c in batch]

            embeddings = self._get_embeddings(texts)

            # Upsert (won't duplicate)
            self._collection.upsert(
                ids=ids,
                embeddings=embeddings,
                documents=texts,
                metadatas=metadatas
            )
            total += len(batch)

        print(f"   ✅ {path.name}: {total} chunks indexed")
        return total

    async def ingest_directory(self, dir_path: str) -> Dict:
        """Bulk index all files in a directory"""
        results = {"total_files": 0, "total_chunks": 0, "errors": []}
        dir_path = Path(dir_path)

        supported = {".pdf",".docx",".doc",".xlsx",".xls",".csv",".pptx",
                     ".txt",".md",".py",".js",".ts",".json",".html",".log"}

        for file_path in dir_path.rglob("*"):
            if file_path.is_file() and file_path.suffix.lower() in supported:
                try:
                    chunks = await self.ingest_file(str(file_path))
                    results["total_files"] += 1
                    results["total_chunks"] += chunks
                except Exception as e:
                    results["errors"].append({"file": str(file_path), "error": str(e)})

        return results

    async def search(self, query: str, top_k: int = 5) -> List[Dict]:
        """Semantic search across all indexed documents"""
        if not self._collection or self._collection.count() == 0:
            return []

        query_embedding = self._get_embeddings([query])[0]

        results = self._collection.query(
            query_embeddings=[query_embedding],
            n_results=min(top_k, self._collection.count()),
            include=["documents", "metadatas", "distances"]
        )

        docs = []
        if results["documents"] and results["documents"][0]:
            for doc, meta, dist in zip(
                results["documents"][0],
                results["metadatas"][0],
                results["distances"][0]
            ):
                docs.append({
                    "content": doc,
                    "source": meta.get("source", "Unknown"),
                    "chunk_index": meta.get("chunk_index", 0),
                    "relevance_score": round(1 - dist, 3)
                })

        return docs

    async def list_documents(self) -> List[Dict]:
        """List all unique documents in the index"""
        if not self._collection:
            return []

        results = self._collection.get(include=["metadatas"])
        sources = {}
        for meta in results.get("metadatas", []):
            src = meta.get("source", "Unknown")
            sources[src] = sources.get(src, 0) + 1

        return [{"filename": k, "chunks": v} for k, v in sorted(sources.items())]

    async def delete_document(self, doc_name: str):
        """Remove a document from the index"""
        if not self._collection:
            return
        results = self._collection.get(where={"source": doc_name})
        if results["ids"]:
            self._collection.delete(ids=results["ids"])

    def get_stats(self) -> Dict:
        if not self._collection:
            return {"status": "offline"}
        return {
            "total_chunks": self._collection.count(),
            "db_path": self.db_path,
            "status": "ready"
        }
