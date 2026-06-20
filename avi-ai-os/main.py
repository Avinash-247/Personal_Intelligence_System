"""
AVI AI OS - Main Backend Server
Run with: uvicorn main:app --reload --port 8000
"""

import os
import json
import asyncio
from pathlib import Path
from typing import Optional, List
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, UploadFile, File, Form, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
from rich import print as rprint

load_dotenv()

# Import Avi modules
from backend.llm_engine import AviLLM
from backend.rag_engine import AviRAG
from backend.agent_engine import AviAgents
from backend.web_search import AviWebSearch
from backend.voice_engine import AviVoice

# ─── Startup ──────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    rprint("[bold green]🚀 Avi AI OS booting up...[/bold green]")
    app.state.llm = AviLLM()
    app.state.rag = AviRAG()
    app.state.agents = AviAgents(app.state.llm)
    app.state.search = AviWebSearch()
    app.state.voice = AviVoice()
    rprint("[bold green]✅ Avi AI OS ready! Nee kosam matrame.[/bold green]")
    yield
    rprint("[yellow]Shutting down Avi AI OS...[/yellow]")

app = FastAPI(
    title="Avi AI OS",
    description="Your Personal AI Operating System",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve frontend
app.mount("/static", StaticFiles(directory="static"), name="static")

# ─── Models ───────────────────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    message: str
    mode: str = "normal"       # normal | tenglish | agent | rag | web
    conversation_history: List[dict] = []
    use_rag: bool = False
    use_web: bool = False
    language: str = "tenglish"

class ChatResponse(BaseModel):
    reply: str
    mode: str
    sources: List[dict] = []
    agents_used: List[str] = []
    web_results: List[dict] = []

# ─── Routes ───────────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def root():
    return FileResponse("static/index.html")

@app.get("/health")
async def health():
    return {"status": "running", "message": "Avi AI OS is alive! Nenu ready unnanu."}

@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    """Main chat endpoint"""
    llm: AviLLM = app.state.llm
    rag: AviRAG = app.state.rag
    agents: AviAgents = app.state.agents
    search: AviWebSearch = app.state.search

    sources = []
    agents_used = []
    web_results = []
    context = ""

    # RAG: Pull from documents if requested or mode is "rag"
    if req.use_rag or req.mode == "rag":
        docs = await rag.search(req.message, top_k=5)
        if docs:
            context += "\n\n[DOCUMENT CONTEXT]\n"
            for d in docs:
                context += f"Source: {d['source']}\n{d['content']}\n---\n"
                sources.append({"file": d["source"], "chunk": d["content"][:200]})

    # Web Search: Pull live info if requested or mode is "web"
    if req.use_web or req.mode == "web":
        results = await search.search(req.message)
        if results:
            context += "\n\n[WEB SEARCH RESULTS]\n"
            for r in results[:3]:
                context += f"Title: {r['title']}\nURL: {r['url']}\nSnippet: {r['snippet']}\n---\n"
                web_results.append(r)

    # Agentic mode: decompose into sub-agents
    if req.mode == "agent":
        reply, agents_used = await agents.run(req.message, context, req.conversation_history)
    else:
        reply = await llm.chat(
            message=req.message,
            mode=req.mode,
            history=req.conversation_history,
            context=context
        )

    return ChatResponse(
        reply=reply,
        mode=req.mode,
        sources=sources,
        agents_used=agents_used,
        web_results=web_results
    )

@app.post("/upload")
async def upload_document(files: List[UploadFile] = File(...)):
    """Upload documents to RAG"""
    rag: AviRAG = app.state.rag
    results = []
    upload_dir = Path(os.getenv("UPLOAD_DIR", "./data/uploads"))
    upload_dir.mkdir(parents=True, exist_ok=True)

    for file in files:
        try:
            file_path = upload_dir / file.filename
            content = await file.read()
            with open(file_path, "wb") as f:
                f.write(content)

            # Index into RAG
            chunks = await rag.ingest_file(str(file_path))
            results.append({
                "filename": file.filename,
                "status": "indexed",
                "chunks": chunks,
                "size_kb": len(content) // 1024
            })
        except Exception as e:
            results.append({"filename": file.filename, "status": "error", "error": str(e)})

    return {"uploaded": len(results), "files": results}

@app.get("/documents")
async def list_documents():
    """List all indexed documents"""
    rag: AviRAG = app.state.rag
    docs = await rag.list_documents()
    return {"total": len(docs), "documents": docs}

@app.delete("/documents/{doc_id}")
async def delete_document(doc_id: str):
    rag: AviRAG = app.state.rag
    await rag.delete_document(doc_id)
    return {"status": "deleted", "id": doc_id}

@app.post("/voice/transcribe")
async def transcribe_audio(audio: UploadFile = File(...)):
    """Transcribe spoken audio to text"""
    voice: AviVoice = app.state.voice
    content = await audio.read()
    text = await voice.transcribe(content)
    return {"transcript": text}

@app.get("/voice/speak")
async def speak_text(text: str, lang: str = "te"):
    """Convert text to speech"""
    voice: AviVoice = app.state.voice
    audio_path = await voice.speak(text, lang)
    return FileResponse(audio_path, media_type="audio/mpeg")

@app.websocket("/ws/chat")
async def websocket_chat(websocket: WebSocket):
    """WebSocket for real-time streaming chat"""
    await websocket.accept()
    llm: AviLLM = app.state.llm
    rag: AviRAG = app.state.rag
    search: AviWebSearch = app.state.search

    try:
        while True:
            data = await websocket.receive_json()
            message = data.get("message", "")
            mode = data.get("mode", "normal")
            history = data.get("history", [])
            use_rag = data.get("use_rag", False)
            use_web = data.get("use_web", False)

            context = ""
            if use_rag:
                docs = await rag.search(message, top_k=3)
                if docs:
                    context = "\n".join([d["content"] for d in docs])

            if use_web:
                results = await search.search(message)
                if results:
                    context += "\n".join([r["snippet"] for r in results[:2]])

            # Stream tokens
            await websocket.send_json({"type": "start"})
            async for token in llm.stream_chat(message, mode, history, context):
                await websocket.send_json({"type": "token", "content": token})
            await websocket.send_json({"type": "end"})

    except WebSocketDisconnect:
        pass
    except Exception as e:
        await websocket.send_json({"type": "error", "content": str(e)})

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", 8000)),
        reload=True,
        log_level="info"
    )
