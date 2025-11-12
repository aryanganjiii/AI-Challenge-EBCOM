from __future__ import annotations
import os, re, traceback
from typing import List, Dict, Tuple
from ..Core.schemas import SearchResult
from .lc_search import LangChainSearch
from .gapgpt_search import GapGptSearch
from ..LLM.gapgpt_client import GapGptClient

DEBUG_SEARCH = os.getenv("DEBUG_SEARCH", "0").lower() in ("1", "true", "yes")

def _log(msg: str):
    if DEBUG_SEARCH:
        print(f"[CompositeSearch] {msg}")

def _expand_query(llm: GapGptClient, q: str) -> str:
    prompt = (
        "Translate this question to English and add 3–6 succinct web-search keywords; "
        "return a single short line, no extra text.\nQ: " + q
    )
    try:
        out = llm.complete_markdown(prompt).strip()
        out = out.replace("\n", " ").strip()
        out = re.sub(r'^(?:Q:\s*)?', '', out, flags=re.I)
        out = re.sub(r'\bKeywords?:\b', '', out, flags=re.I).strip()
        _log(f"expand -> {out[:120]}{'...' if len(out)>120 else ''}")
        return out or q
    except Exception as e:
        _log(f"expand_query ERROR: {e.__class__.__name__}: {e}")
        _log(traceback.format_exc())
        return q

def _norm_url(u: str) -> str:
    u = (u or "").strip().lower()
    u = re.sub(r"^https?://(www\.)?", "https://", u)
    u = u[:-1] if u.endswith("/") else u
    return u

def _dedupe_merge(*lists: List[SearchResult], max_k: int) -> List[SearchResult]:
    seen: Dict[str, bool] = {}
    merged: List[SearchResult] = []
    for L in lists:
        for item in L or []:
            key = _norm_url(str(item.url))
            if not key or key in seen:
                continue
            merged.append(item)
            seen[key] = True
            if len(merged) >= max_k:
                return merged
    return merged

class CompositeSearch:

    def __init__(self, tavily: LangChainSearch | None = None, llm: GapGptClient | None = None):
        self.primary = tavily or LangChainSearch()
        self.llm = llm or GapGptClient()
        try:
            self.fallback = GapGptSearch(llm=self.llm)
            _log("GapGptSearch initialized.")
        except Exception as e:
            self.fallback = None
            _log(f"GapGptSearch INIT ERROR: {e.__class__.__name__}: {e}")
            _log(traceback.format_exc())

        self.last_summary: str | None = None

    def _run_tavily_both(self, query: str, k: int, q2: str | None) -> Tuple[List[SearchResult], List[SearchResult]]:
        try:
            _log(f"Tavily search (primary) q='{query}' k={k}")
            r1 = self.primary.search(query, k=k)
            _log(f"Tavily primary -> {len(r1)}")
        except Exception as e:
            _log(f"Tavily primary ERROR: {e.__class__.__name__}: {e}")
            _log(traceback.format_exc())
            r1 = []

        r2: List[SearchResult] = []
        if q2 and q2 != query:
            try:
                _log(f"Tavily search (expanded) q2='{q2}' k={k}")
                r2 = self.primary.search(q2, k=k)
                _log(f"Tavily expanded -> {len(r2)}")
            except Exception as e:
                _log(f"Tavily expanded ERROR: {e.__class__.__name__}: {e}")
                _log(traceback.format_exc())
        return r1, r2

    def _run_gapgpt_both(self, query: str, k: int, q2: str | None) -> Tuple[List[SearchResult], List[SearchResult]]:
        if not self.fallback:
            return [], []
        try:
            _log(f"GapGptSearch (primary) q='{query}' k={k}")
            r3 = self.fallback.search(query, k=k)
            _log(f"GapGpt primary -> {len(r3)}")
        except Exception as e:
            _log(f"GapGpt primary ERROR: {e.__class__.__name__}: {e}")
            _log(traceback.format_exc())
            r3 = []

        r4: List[SearchResult] = []
        if q2:
            try:
                _log(f"GapGptSearch (expanded) q2='{q2}' k={k}")
                r4 = self.fallback.search(q2, k=k)
                _log(f"GapGpt expanded -> {len(r4)}")
            except Exception as e:
                _log(f"GapGpt expanded ERROR: {e.__class__.__name__}: {e}")
                _log(traceback.format_exc())
        return r3, r4

    def _build_summary(
        self,
        r_tav_primary: List[SearchResult],
        r_tav_exp: List[SearchResult],
        r_gpt_primary: List[SearchResult],
        r_gpt_exp: List[SearchResult],
        merged: List[SearchResult],
    ) -> str:
        def _top_titles(results: List[SearchResult], n: int = 3) -> str:
            titles = [r.title for r in results[:n]]
            return " • ".join(titles) if titles else "-"

        summary = (
            "Search engines summary:\n"
            f"- Tavily: primary={len(r_tav_primary)}, expanded={len(r_tav_exp)} | top: {_top_titles(r_tav_primary or r_tav_exp)}\n"
            f"- GapGPT: primary={len(r_gpt_primary)}, expanded={len(r_gpt_exp)} | top: {_top_titles(r_gpt_primary or r_gpt_exp)}\n"
            f"- Merged unique: {len(merged)} | top: {_top_titles(merged)}"
        )
        return summary

    def search(self, query: str, k: int = 6) -> List[SearchResult]:
        q2 = _expand_query(self.llm, query)
        r_tav_primary, r_tav_expanded = self._run_tavily_both(query, k, q2)
        r_gpt_primary, r_gpt_expanded = self._run_gapgpt_both(query, k, q2)
        merged = _dedupe_merge(
            r_tav_primary, r_tav_expanded,
            r_gpt_primary, r_gpt_expanded,
            max_k=k
        )


        self.last_summary = self._build_summary(
            r_tav_primary, r_tav_expanded, r_gpt_primary, r_gpt_expanded, merged
        )
        _log(self.last_summary)

        return merged
