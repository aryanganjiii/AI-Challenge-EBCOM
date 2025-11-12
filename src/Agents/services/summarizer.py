from __future__ import annotations
from typing import List
from ...Core.schemas import FetchedDoc, PerSourceSummary
from ...LLM.gapgpt_client import GapGptClient
from .prompt_renderer import PromptRenderer
from .json_parser import JsonParser
from .language import LanguageService

class Summarizer:
    def __init__(self, llm: GapGptClient, prompts: PromptRenderer, parser: JsonParser, lang: LanguageService):
        self.llm = llm
        self.prompts = prompts
        self.parser = parser
        self.lang = lang

    def per_source(self, topic: str, docs: List[FetchedDoc]) -> List[PerSourceSummary]:
        summaries: List[PerSourceSummary] = []
        lang = self.lang.detect(topic)
        note = self.lang.note_for_summary(lang)

        for doc in docs:
            source_text = (doc.text or doc.title)[:8000]
            prompt = self.prompts.per_source(topic=topic, source_text=source_text, lang_note=note)
            raw = self.llm.complete_json(prompt)
            data = self.parser.try_parse(raw)
            if not isinstance(data, dict):
                # fallback minimal
                key_points = [f"(Failed JSON parse) Key points from: {doc.title}"]
                caveats = ["Model returned non-JSON; treated as fallback."]
            else:
                key_points = [str(x).strip() for x in data.get("key_points", [])][:8]
                caveats = [str(x).strip() for x in data.get("caveats", [])][:6]

            summaries.append(
                PerSourceSummary(
                    source_id=doc.source_id,
                    title=doc.title,
                    url=doc.url,
                    key_points=key_points,
                    caveats=caveats,
                )
            )
        return summaries
