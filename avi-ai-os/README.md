# 🤖 Avi AI OS — Your Personal Intelligence System

> **Nee kosam matrame** — Built exclusively for you. Follows only your instructions.

---

## ✨ What Avi Can Do

| Feature | Details |
|---|---|
| 🧠 **Brain** | NVIDIA Llama 3.1 405B (free) + Anthropic Claude fallback |
| 📚 **RAG Memory** | Index & search 10,000+ documents (PDF, DOCX, XLSX, etc.) |
| 🌐 **Web Search** | Real-time internet via Tavily + DuckDuckGo (free) |
| 🤖 **AI Agents** | 6 specialists: Researcher, Writer, Planner, DevOps, Memory, Analyst |
| 🎤 **Voice** | Telugu + English speech-to-text (Whisper) + text-to-speech (gTTS) |
| 🇮🇳 **Tenglish** | Speaks Telugu+English mix naturally: "naa schedule cheppu!" |
| 💻 **Code** | Writes, debugs, explains code in any language |
| ⚡ **Streaming** | Real-time response streaming via WebSocket |

---

## 🚀 Quick Start

### Step 1 — Get Your Free NVIDIA API Key
1. Go to **https://build.nvidia.com**
2. Sign up (free)
3. Go to API Keys → Create key
4. Copy your key (starts with `nvapi-...`)

### Step 2 — Install & Run

**Windows:**
```
Double-click start_windows.bat
```

**Mac / Linux:**
```bash
chmod +x start_mac_linux.sh
./start_mac_linux.sh
```

**Manual (VS Code):**
```bash
# 1. Create virtual environment
python -m venv venv

# 2. Activate it
# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate

# 3. Install packages
pip install -r requirements.txt

# 4. Set up your keys
copy .env.example .env    # Windows
cp .env.example .env      # Mac/Linux
# Then edit .env and paste your NVIDIA API key

# 5. Start server
python main.py
# OR
uvicorn main:app --reload --port 8000
```

### Step 3 — Open Avi
Open your browser: **http://localhost:8000**

---

## 🔑 API Keys (Where to Get Free Keys)

| Service | Get Key From | Free Tier |
|---|---|---|
| **NVIDIA NIM** | https://build.nvidia.com | ✅ Free credits, Llama 3.1 405B |
| **Tavily Search** | https://tavily.com | ✅ 1000 searches/month free |
| **Anthropic** | https://console.anthropic.com | Paid, but optional fallback |

> **Minimum requirement:** Only NVIDIA API key is needed! Everything else is optional.

---

## 📁 Project Structure

```
avi-ai-os/
├── main.py                 ← FastAPI server (start here)
├── requirements.txt        ← All Python packages
├── .env.example            ← Copy to .env and add your keys
├── start_windows.bat       ← One-click start for Windows
├── start_mac_linux.sh      ← One-click start for Mac/Linux
│
├── backend/
│   ├── llm_engine.py       ← NVIDIA NIM + Anthropic LLM
│   ├── rag_engine.py       ← ChromaDB document indexing (10k+ docs)
│   ├── agent_engine.py     ← Multi-agent AI coordination
│   ├── web_search.py       ← Tavily + DuckDuckGo search
│   └── voice_engine.py     ← Whisper STT + gTTS TTS
│
├── static/
│   └── index.html          ← Full frontend UI
│
├── data/
│   ├── uploads/            ← Your uploaded documents go here
│   ├── vectordb/           ← ChromaDB vector database
│   └── voice_cache/        ← Cached TTS audio files
│
└── .vscode/
    ├── launch.json         ← VS Code run config (F5 to start)
    └── settings.json       ← VS Code settings
```

---

## 🎤 Voice Usage

**Speaking to Avi:**
- Click the microphone button 🎤
- Speak in Telugu, English, or Tenglish
- Avi transcribes and responds

**Avi speaking back:**
- Turn on "Voice Reply" toggle
- Avi reads responses aloud in Telugu/English

**Tenglish examples:**
- "naa schedule em undi?"
- "ivi documents lo search cheyyi AI gurinchi"
- "Python code rayi file read cheyyataniki"

---

## 📚 Uploading Documents

1. Click **Upload Docs** in sidebar or 📎 button
2. Drag & drop your files (or click to browse)
3. Supports: PDF, DOCX, XLSX, CSV, TXT, PPTX, PY, JS, JSON, HTML
4. Avi indexes them automatically
5. Enable **"Use Docs"** toggle when chatting to search them

---

## 🤖 AI Modes

| Mode | What It Does |
|---|---|
| **Normal** | Standard intelligent chat |
| **Tenglish** | Telugu+English mixed responses |
| **Agentic** | 6 AI agents work together on complex tasks |
| **RAG Docs** | Answers from your uploaded documents |
| **Web** | Real-time internet search + answer |
| **Code** | Expert programmer mode |

---

## 🔧 Troubleshooting

**"Cannot connect to backend"**
→ Make sure `python main.py` is running in terminal

**"NVIDIA API error"**
→ Check your NVIDIA_API_KEY in .env file

**"Voice not working"**
→ Allow microphone in browser when prompted

**"Slow responses"**
→ Normal for first request (model loading). Subsequent requests are faster.

**"Document not found in RAG"**
→ Upload the document first using the Upload button

---

## 💡 Tips

- Use **Agentic mode** for complex multi-step tasks
- Upload all your important docs once → Avi remembers forever
- **Tenglish mode** is best for natural Telugu+English conversation  
- Press **Shift+Enter** for new lines in input
- All conversations are private — runs 100% on your machine

---

*Avi AI OS — Built with NVIDIA NIM, FastAPI, ChromaDB, and love* 🙏
