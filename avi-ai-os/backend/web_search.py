"""
Avi Web Search Engine
Primary: Tavily API (free tier - 1000 searches/month)
Fallback: DuckDuckGo (unlimited, no key needed)
"""

import os
import asyncio
import httpx
from typing import List, Dict, Optional
from dotenv import load_dotenv

load_dotenv()

class AviWebSearch:
    def __init__(self):
        self.tavily_key = os.getenv("TAVILY_API_KEY", "")
        self.use_tavily = bool(self.tavily_key and self.tavily_key != "tvly-your-key-here")
        print(f"✅ Web Search: {'Tavily' if self.use_tavily else 'DuckDuckGo (free)'} ready")

    async def search(self, query: str, max_results: int = 5) -> List[Dict]:
        """Search the web for real-time information"""
        if self.use_tavily:
            try:
                return await self._tavily_search(query, max_results)
            except Exception:
                pass
        return await self._duckduckgo_search(query, max_results)

    async def _tavily_search(self, query: str, max_results: int = 5) -> List[Dict]:
        """Tavily AI search — gives clean, structured results"""
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.post(
                "https://api.tavily.com/search",
                json={
                    "api_key": self.tavily_key,
                    "query": query,
                    "max_results": max_results,
                    "search_depth": "advanced",
                    "include_answer": True,
                    "include_raw_content": False,
                }
            )
            data = response.json()

        results = []
        if data.get("answer"):
            results.append({
                "title": "AI Answer",
                "url": "",
                "snippet": data["answer"],
                "source": "tavily"
            })

        for r in data.get("results", [])[:max_results]:
            results.append({
                "title": r.get("title", ""),
                "url": r.get("url", ""),
                "snippet": r.get("content", "")[:500],
                "source": "tavily"
            })

        return results

    async def _duckduckgo_search(self, query: str, max_results: int = 5) -> List[Dict]:
        """DuckDuckGo search — completely free, no API key"""
        try:
            from duckduckgo_search import DDGS
            results = []
            with DDGS() as ddgs:
                for r in ddgs.text(query, max_results=max_results):
                    results.append({
                        "title": r.get("title", ""),
                        "url": r.get("href", ""),
                        "snippet": r.get("body", "")[:500],
                        "source": "duckduckgo"
                    })
            return results
        except ImportError:
            return [{"title": "Search unavailable", "url": "", "snippet": "Install duckduckgo-search: pip install duckduckgo-search", "source": "error"}]
        except Exception as e:
            return [{"title": "Search error", "url": "", "snippet": str(e), "source": "error"}]

    async def search_news(self, query: str, max_results: int = 5) -> List[Dict]:
        """Search specifically for news"""
        try:
            from duckduckgo_search import DDGS
            results = []
            with DDGS() as ddgs:
                for r in ddgs.news(query, max_results=max_results):
                    results.append({
                        "title": r.get("title", ""),
                        "url": r.get("url", ""),
                        "snippet": r.get("body", "")[:500],
                        "date": r.get("date", ""),
                        "source": r.get("source", "")
                    })
            return results
        except Exception as e:
            return await self.search(f"news: {query}", max_results)

    async def fetch_page(self, url: str) -> str:
        """Fetch and extract text from a specific URL"""
        try:
            async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
                headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
                response = await client.get(url, headers=headers)
                # Simple text extraction
                text = response.text
                # Remove HTML tags (basic)
                import re
                text = re.sub(r'<[^>]+>', ' ', text)
                text = re.sub(r'\s+', ' ', text).strip()
                return text[:3000]
        except Exception as e:
            return f"Could not fetch page: {e}"
