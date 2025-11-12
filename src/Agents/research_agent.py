from __future__ import annotations
from typing import List
from ..Core.schemas import ResearchRequest, SearchResult, FetchedDoc, PerSourceSummary
from ..Tools.base_search import SearchClient
from ..Tools.web_fetcher import fetch_and_extract
from ..LLM.gapgpt_client import GapGptClient

from .services.prompt_renderer import PromptRenderer
from .services.json_parser import JsonParser
from .services.language import LanguageService
from .services.citation import CitationService
from .services.summarizer import Summarizer
from .services.synthesizer import Synthesizer

try:
    from ..Tools.gapgpt_search import GapGptSearch
except Exception:
    GapGptSearch = None


class ResearchAgent:

    def __init__(
        self,
        search_client: SearchClient,
        llm: GapGptClient,
        prompt_renderer: PromptRenderer | None = None,
        json_parser: JsonParser | None = None,
        lang_svc: LanguageService | None = None,
        citation_svc: CitationService | None = None,
        summarizer: Summarizer | None = None,
        synthesizer: Synthesizer | None = None,
    ):
        self.search_client = search_client
        self.llm = llm

        self.prompts = prompt_renderer or PromptRenderer()
        self.parser = json_parser or JsonParser(llm=self.llm)
        self.lang = lang_svc or LanguageService()
        self.citations = citation_svc or CitationService()
        self.summarizer = summarizer or Summarizer(llm=self.llm, prompts=self.prompts, parser=self.parser, lang=self.lang)
        self.synthesizer = synthesizer or Synthesizer(llm=self.llm, prompts=self.prompts, parser=self.parser, lang=self.lang, citations=self.citations)

    def _search(self, topic: str, k: int) -> List[SearchResult]:
        try:
            primary = self.search_client.search(topic, k=k)
        except Exception:
            primary = []
        if primary:
            return primary

        try:
            from ..Tools.gapgpt_search import GapGptSearch
            return GapGptSearch(llm=self.llm).search(topic, k=max(6, k))
        except Exception:
            return []


    def _fetch(self, results: List[SearchResult]) -> List[FetchedDoc]:
        docs: List[FetchedDoc] = []
        for r in results:
            try:
                doc = fetch_and_extract(r)
                if not (doc and (doc.text and doc.text.strip())):
                    raise ValueError("empty body")
                docs.append(doc)
            except Exception:

                docs.append(FetchedDoc(
                    source_id=r.source_id,
                    title=r.title,
                    url=r.url,
                    raw_html=None,
                    text=(r.snippet or r.title)
                ))
        return docs

    def run(self, req: ResearchRequest) -> str:
        results = self._search(req.topic, k=req.k)
        if not results:
            return self.synthesizer.failsafe_no_sources(req.topic)

        docs = self._fetch(results)
        per_source: List[PerSourceSummary] = self.summarizer.per_source(req.topic, docs)
        final = self.synthesizer.synthesize(req.topic, per_source)
        return self.synthesizer.to_json(final)
