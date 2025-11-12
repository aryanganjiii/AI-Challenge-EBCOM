from __future__ import annotations
import json
from typing import List, Dict, Set
from ...Core.schemas import PerSourceSummary, FinalSynthesis
from ...LLM.gapgpt_client import GapGptClient
from .prompt_renderer import PromptRenderer
from .json_parser import JsonParser
from .language import LanguageService
from .citation import CitationService


class Synthesizer:

    def __init__(self, llm: GapGptClient, prompts: PromptRenderer, parser: JsonParser,
                 lang: LanguageService, citations: CitationService):
        self.llm = llm
        self.prompts = prompts
        self.parser = parser
        self.lang = lang
        self.cites = citations

    def failsafe_no_sources(self, topic: str) -> str:
        payload = {
            "topic": topic,
            "thesis": "No sources found (Tavily + GAPGPT fallback both returned empty).",
            "points": [],
            "citations": []
        }
        return json.dumps(payload, ensure_ascii=False, indent=2)

    def synthesize(self, topic: str, per_source: List[PerSourceSummary]) -> FinalSynthesis:
        if not per_source:
            return FinalSynthesis(
                topic=topic,
                thesis="No sources were found by both Tavily and the GAPGPT fallback; cannot produce evidence-based synthesis.",
                outline=[],
                consolidated_points=[],
                citations=[],
            )

        summaries_json = self.cites.compact_summaries(per_source, max_chars=8000)
        allowed_sources = self.cites.build_allowed(per_source)
        allowed_sources_json = json.dumps(allowed_sources, ensure_ascii=False)

        lang_code = self.lang.detect(topic)
        prompt = self.prompts.synthesis(
            topic=topic,
            summaries_json=summaries_json,
            allowed_sources_json=allowed_sources_json,
            lang_note=self.lang.note_for_synthesis(lang_code)
        )

        raw = self.llm.complete_json(prompt)
        data = self.parser.try_parse(raw) or self.parser.repair_once(raw)

        thesis, points, model_citations = "", [], []
        if isinstance(data, dict):
            thesis = str(data.get("thesis", "")).strip()
            points = [str(x).strip() for x in data.get("points", [])]
            model_citations = data.get("citations", []) or []
        else:
            thesis, points, model_citations = "Synthesis failed to parse JSON", [], []

        thesis, points, used_ids = self.cites.ensure_inline(thesis, points, per_source, max_ids=3)

        allowed_ids: Set[str] = {a["source_id"] for a in allowed_sources}
        used_ids = used_ids & allowed_ids

        try:
            target_ids_list = self.cites.expand_citations(used_ids, allowed_sources, topic, min_total=5, max_total=8)
        except TypeError:
            target_ids_list = self.cites.expand_citations(used_ids, allowed_sources, min_total=5, max_total=8)
        target_ids = set(target_ids_list) & allowed_ids

        thesis = self.cites.ensure_thesis_has_citation(thesis, target_ids, min_ids=3)
        points = self.cites.distribute_missing_citations(points, [sid for sid in target_ids_list])

        index: Dict[str, Dict[str, str]] = {a["source_id"]: {"title": a["title"], "url": a["url"]} for a in allowed_sources}
        finally_used: Set[str] = self.cites.find_ids(thesis, points) & allowed_ids

        final_citations: List[Dict[str, str]] = []
        seen: Set[str] = set()

        for c in (model_citations or []):
            sid = str(c.get("source_id", "")).strip()
            if sid in finally_used and sid in index and sid not in seen:
                title = c.get("title") or index[sid]["title"]
                url = c.get("url") or index[sid]["url"]
                final_citations.append({"source_id": sid, "title": title, "url": url})
                seen.add(sid)

        for sid in sorted(finally_used):
            if sid not in seen and sid in index:
                final_citations.append({"source_id": sid, "title": index[sid]["title"], "url": index[sid]["url"]})
                seen.add(sid)

        thesis = self.cites.ensure_thesis_length(thesis, points, min_words=120, max_words=220)
        thesis = self.cites.ensure_thesis_has_citation(thesis, finally_used, min_ids=3)

        return FinalSynthesis(
            topic=topic,
            thesis=thesis,
            outline=[],
            consolidated_points=points,
            citations=[
                PerSourceSummary(
                    source_id=c["source_id"], title=c["title"], url=c["url"],
                    key_points=[], caveats=[]
                ) for c in final_citations
            ],
        )

    @staticmethod
    def to_json(synthesis: FinalSynthesis) -> str:
        payload = {
            "topic": synthesis.topic,
            "thesis": synthesis.thesis,
            "points": synthesis.consolidated_points,
            "citations": [
                {"source_id": c.source_id, "title": c.title, "url": str(c.url)}
                for c in synthesis.citations
            ],
        }
        return json.dumps(payload, ensure_ascii=False, indent=2)
