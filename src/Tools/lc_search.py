from __future__ import annotations
import json
from typing import List, Any, Iterable
from pydantic import HttpUrl
from langchain_community.tools.tavily_search import TavilySearchResults
from ..Core.schemas import SearchResult
from ..config import CONFIG


class LangChainSearch:

    def __init__(self, api_key: str | None = None, max_results: int = 10):
        self.api_key = api_key or getattr(CONFIG.search, "tavily_api_key", "")
        if not self.api_key:
            raise ValueError("TAVILY_API_KEY is required for LangChain Tavily search.")
        self.tool = TavilySearchResults(max_results=max_results, tavily_api_key=self.api_key)

    def _invoke_tool(self, query: str) -> Any:

        try:
            return self.tool.invoke({"query": query})
        except Exception:
            pass
        try:
            return self.tool.invoke(query)
        except Exception:
            pass
        try:
            return self.tool.run(query)
        except Exception:
            pass
        return []

    @staticmethod
    def _coerce_to_items(raw: Any) -> Iterable[dict]:

        if isinstance(raw, list) and all(isinstance(x, dict) for x in raw):
            return raw

        if isinstance(raw, str):
            s = raw.strip()
            if (s.startswith("[") and s.endswith("]")) or (s.startswith("{") and s.endswith("}")):
                try:
                    parsed = json.loads(s)
                    if isinstance(parsed, list) and all(isinstance(x, dict) for x in parsed):
                        return parsed
                    if isinstance(parsed, dict):
                        return [parsed]
                except Exception:
                    pass
            return [{"url": s if s.startswith("http") else None, "title": None, "content": s}]

        if isinstance(raw, list) and all(isinstance(x, str) for x in raw):
            items = []
            for s in raw:
                s = s.strip()
                d = {"url": s if s.startswith("http") else None, "title": None, "content": s}
                items.append(d)
            return items

        return []

    def search(self, query: str, k: int = 5) -> List[SearchResult]:
        raw = self._invoke_tool(query)
        items = list(self._coerce_to_items(raw))
        results: List[SearchResult] = []

        for idx, item in enumerate(items[: max(1, k)], start=1):
            link = item.get("url") if isinstance(item, dict) else None
            title = item.get("title") if isinstance(item, dict) else None
            content = item.get("content") if isinstance(item, dict) else None

            if not title:
                title = f"Result {idx}"
            if not link and isinstance(content, str) and content.startswith("http"):
                link = content

            if not link:
                continue

            try:
                url = HttpUrl(link)
            except Exception:
                continue

            results.append(
                SearchResult(
                    source_id=f"S{idx}",
                    title=title,
                    url=url,
                    snippet=content or None,
                )
            )
        return results
