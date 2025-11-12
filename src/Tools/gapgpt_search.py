from __future__ import annotations
import json, re
from typing import List, Dict, Any, Optional
from pydantic import AnyHttpUrl, ValidationError
from ..Core.schemas import SearchResult
from ..LLM.gapgpt_client import GapGptClient

def _strip_codefence(raw: str) -> str:
    raw = (raw or "").strip()
    if raw.startswith("```"):
        raw = raw.strip("`")
        i = raw.find("[")
        if i != -1:
            raw = raw[i:]
    return raw.strip()


def _normalize_items(items: Any, k: int) -> List[Dict[str, str]]:

    if isinstance(items, dict):
        for key in ("items", "results", "data"):
            if key in items and isinstance(items[key], list):
                items = items[key]
                break
    if not isinstance(items, list):
        return []

    out: List[Dict[str, str]] = []
    for idx, it in enumerate(items[:k], start=1):
        if not isinstance(it, dict):
            continue
        title = (it.get("title") or it.get("name") or f"Result {idx}").strip()
        url = (it.get("url") or it.get("link") or it.get("href") or "").strip()
        snippet = (it.get("snippet") or it.get("summary") or it.get("description") or "").strip()
        if not url or not re.match(r"^https?://", url, flags=re.I):
            continue
        out.append({"title": title, "url": url, "snippet": snippet})
    return out


class GapGptSearch:

    def __init__(self, llm: Optional[GapGptClient] = None):
        self.llm = llm or GapGptClient()

    def _render_prompt(self, topic: str, k: int) -> str:
        base = """You are a web-savvy research assistant.

Task:
Given a user topic, propose a ranked list of publicly-accessible web pages
that directly help answer the topic.

Constraints:
- Output MUST be VALID JSON only.
- Return at most {k} items.
- Each item MUST have: title (string), url (string), snippet (1–2 sentences).
- Do NOT include paywalled or login-only pages.

Topic:
{topic}

Return JSON like:
[
  {{"title":"...", "url":"https://...", "snippet":"..."}}
]
"""
        return base.format(topic=topic, k=max(1, k))

    def _render_repair_prompt(self, previous_output: str, k: int) -> str:
        return (
            "Your previous output was not a valid JSON array of objects having "
            "`title`, `url`, and `snippet`. "
            f"Return ONLY a VALID JSON array with up to {k} items. No prose, no markdown.\n\n"
            "Example:\n"
            "[\n  {\"title\":\"Example\",\"url\":\"https://example.com\",\"snippet\":\"one line\"}\n]\n\n"
            "Previous output:\n" + previous_output
        )

    def search(self, query: str, k: int = 6) -> List[SearchResult]:
        prompt = self._render_prompt(query, k)
        raw = self.llm.complete_json(prompt)
        raw_clean = _strip_codefence(raw)

        try:
            parsed = json.loads(raw_clean)
        except Exception:
            repair_prompt = self._render_repair_prompt(raw or "", k)
            repaired = self.llm.complete_json(repair_prompt)
            repaired_clean = _strip_codefence(repaired)
            try:
                parsed = json.loads(repaired_clean)
            except Exception:
                parsed = []

        items = _normalize_items(parsed, k)
        results: List[SearchResult] = []
        for idx, it in enumerate(items, start=1):
            title, url, snippet = it["title"], it["url"], it["snippet"]
            try:
                results.append(
                    SearchResult(
                        source_id=f"S{idx}",
                        title=title,
                        url=AnyHttpUrl(url),
                        snippet=snippet or None
                    )
                )
            except ValidationError:
                try:
                    results.append(
                        SearchResult(
                            source_id=f"S{idx}",
                            title=title,
                            url=str(url),
                            snippet=snippet or None
                        )
                    )
                except Exception:
                    continue

        return results
