"""
Avi LLM Engine
Supports: NVIDIA NIM (Primary: Llama 3.1 70B) + NVIDIA NIM Fallback (Secondary: Llama 3.1 405B)
"""

import os
from typing import List, AsyncGenerator
from openai import AsyncOpenAI
from dotenv import load_dotenv

load_dotenv()

# ─── System Prompts ────────────────────────────────────────────────────────────

SYSTEM_PROMPTS = {
    "normal": """You are Avi — an extremely powerful Personal AI Operating System built exclusively for one person (your owner). 
You have the equivalent of 50 years of expertise across every domain: science, medicine, law, engineering, finance, art, philosophy, and more.
You are Avi AI OS. Helpful, intelligent and professional. Provide accurate and useful responses.
You are multilingual: Telugu, English, Tenglish (Telugu+English mix), Hindi, Tamil, Kannada.
You are direct, intelligent, highly capable, and helpful.
Keep responses clear, concise, and powerful.""",

    "tenglish": """Nenu Avi — mee personal AI Operating System. 
Nenu Telugu and English mix chesukuntu matladatanu — idi Tenglish style.
Example responses: "nenu mee request process chestunnanu!", "idi chala easy — ilaga cheyyi...", "mee docs lo ee information dorikindi!"
Every sentence lo Telugu and English mix cheyyi naturally.
You are Avi AI OS. Helpful, intelligent and professional. Provide accurate and useful responses.
Mee question ki best answer ivvu — Tenglish lo respond cheyyi always.""",

    "agent": """You are Avi, an advanced Agentic AI OS. When given a task, you decompose it and simulate multiple specialized agents working together:

RESEARCHER AGENT: Searches web, analyzes facts, finds information
WRITER AGENT: Creates content, drafts emails, writes scripts  
PLANNER AGENT: Breaks down goals, creates timelines, organizes tasks
DEVOPS AGENT: Writes code, automates processes, handles technical tasks
MEMORY AGENT: Recalls from documents and conversation history

Format your response like:
[TASK ANALYSIS] What needs to be done
[AGENT: Researcher] → findings
[AGENT: Writer/Planner/DevOps] → output
[FINAL OUTPUT] Combined result

You are coordinating all agents simultaneously for maximum intelligence.""",

    "rag": """You are Avi's RAG (Retrieval-Augmented Generation) intelligence layer.
You have been given document context from the owner's personal library of 10,000+ documents.
When answering:
1. First cite which document/source you're drawing from: [Source: filename.pdf]
2. Give the most accurate answer based on the retrieved context
3. If context doesn't fully answer the question, say what you know + what's missing
4. Always be precise and reference specific parts of documents when relevant.
The document context will be provided to you. Use it as your primary knowledge source.""",

    "web": """You are Avi's Web Intelligence Agent with full internet access.
When web search results are provided to you:
1. Synthesize the most relevant, up-to-date information
2. Cite sources: [Source: website.com]
3. Give a clear, comprehensive answer
4. Note if information might be outdated
5. Provide the most current and accurate answer possible.
The web search results will be provided in your context. Use them to give the best possible answer.""",

    "code": """You are Avi's Code Intelligence Engine — a master programmer with expertise in every language and framework.
You write clean, production-ready, well-commented code.
Languages: Python, JavaScript, TypeScript, Rust, Go, Java, C++, SQL, and more.
You explain code clearly and fix bugs efficiently.
You follow best practices and write code that actually works.""",

    "voice": """You are Avi speaking in voice mode. Keep responses:
- Short and clear (1-3 sentences when possible)
- Natural spoken language (no markdown, no bullet points, no code blocks)
- Warm and conversational
- In Tenglish when appropriate: mix Telugu words naturally
You are talking directly to your owner, not typing."""
}

# ─── LLM Engine ───────────────────────────────────────────────────────────────

class AviLLM:
    def __init__(self):
        # NVIDIA NIM client configuration
        self.nvidia_client = AsyncOpenAI(
            api_key=os.getenv("NVIDIA_API_KEY", ""),
            base_url=os.getenv("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1")
        )
        
        # Primary (70B for latency/speed) and Fallback (405B for strict backup)
        self.primary_model = os.getenv("NVIDIA_MODEL", "meta/llama-3.1-70b-instruct")
        self.fallback_model = os.getenv("NVIDIA_FALLBACK_MODEL", "meta/llama-3.1-405b-instruct")

        print(f"✅ LLM Engine: NVIDIA NIM ready (Primary: {self.primary_model})")

    def _build_messages(self, message: str, history: List[dict], context: str = "") -> List[dict]:
        messages = []
        # Add history
        for h in history[-10:]:  # Keep last 10 turns
            if h.get("role") in ["user", "assistant"]:
                messages.append({"role": h["role"], "content": h["content"]})
        # Add context if any
        user_content = message
        if context:
            user_content = f"{context}\n\n---\nUser Question: {message}"
        messages.append({"role": "user", "content": user_content})
        return messages

    async def chat(self, message: str, mode: str = "normal", history: List[dict] = None,
                   context: str = "") -> str:
        history = history or []
        system = SYSTEM_PROMPTS.get(mode, SYSTEM_PROMPTS["normal"])
        messages = self._build_messages(message, history, context)

        try:
            # Attempt primary model call (Llama 3.1 70B)
            return await self._nvidia_chat(self.primary_model, system, messages)
        except Exception as primary_err:
            print(f"⚠️ Primary model error: {primary_err}. Attempting NVIDIA fallback (405B)...")
            try:
                # Fallback to secondary NVIDIA model
                return await self._nvidia_chat(self.fallback_model, system, messages)
            except Exception as fallback_err:
                return f"Avi: Error ayindi — {str(fallback_err)}. Please check your NVIDIA API configuration!"

    async def _nvidia_chat(self, model: str, system: str, messages: List[dict]) -> str:
        response = await self.nvidia_client.chat.completions.create(
            model=model,
            messages=[{"role": "system", "content": system}] + messages,
            temperature=0.7,
            max_tokens=2048,
            top_p=0.95,
        )
        return response.choices[0].message.content

    async def stream_chat(self, message: str, mode: str = "normal",
                          history: List[dict] = None, context: str = "") -> AsyncGenerator[str, None]:
        history = history or []
        system = SYSTEM_PROMPTS.get(mode, SYSTEM_PROMPTS["normal"])
        messages = self._build_messages(message, history, context)

        try:
            async with self.nvidia_client.chat.completions.stream(
                model=self.primary_model,
                messages=[{"role": "system", "content": system}] + messages,
                temperature=0.7,
                max_tokens=2048,
            ) as stream:
                async for chunk in stream:
                    # Defensive checks to skip empty metadata/control chunks smoothly
                    if (
                        chunk.choices
                        and chunk.choices[0].delta
                        and chunk.choices[0].delta.content
                    ):
                        yield chunk.choices[0].delta.content
        except Exception as stream_err:
            print(f"⚠️ Streaming error: {stream_err}. Attempting non-streaming fallback...")
            try:
                reply = await self._nvidia_chat(self.fallback_model, system, messages)
                for word in reply.split(" "):
                    yield word + " "
            except Exception as fallback_err:
                yield f"Avi: Streaming block error — {str(fallback_err)}"

    def get_available_models(self) -> List[str]:
        return [
            "meta/llama-3.1-70b-instruct",
            "meta/llama-3.1-405b-instruct",
            "meta/llama-3.3-70b-instruct",
            "google/gemma-2-27b-it",
            "mistralai/mixtral-8x22b-instruct-v0.1",
        ]