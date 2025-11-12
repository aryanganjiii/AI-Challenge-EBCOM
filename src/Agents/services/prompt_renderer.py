from __future__ import annotations
from ...Core.prompts import PER_SOURCE_SUMMARY_PROMPT, FINAL_SYNTHESIS_PROMPT

class PromptRenderer:
    _ALLOWED_KEYS = {"topic", "summaries_json", "allowed_sources_json", "source_text"}

    @staticmethod
    def _safe_format(template: str, **kwargs) -> str:
        t = template
        for k in PromptRenderer._ALLOWED_KEYS:
            t = t.replace(f"{{{k}}}", f"@@{k}@@")
        t = t.replace("{", "{{").replace("}", "}}")
        for k in PromptRenderer._ALLOWED_KEYS:
            t = t.replace(f"@@{k}@@", f"{{{k}}}")
        return t.format(**{k: kwargs.get(k, "") for k in PromptRenderer._ALLOWED_KEYS})

    def per_source(self, *, topic: str, source_text: str, lang_note: str = "") -> str:
        base = self._safe_format(PER_SOURCE_SUMMARY_PROMPT, topic=topic, source_text=source_text[:8000])
        return base + (lang_note or "")

    def synthesis(self, *, topic: str, summaries_json: str, allowed_sources_json: str | None, lang_note: str = "") -> str:
        if "{allowed_sources_json}" in FINAL_SYNTHESIS_PROMPT and allowed_sources_json is not None:
            base = self._safe_format(
                FINAL_SYNTHESIS_PROMPT,
                topic=topic,
                summaries_json=summaries_json,
                allowed_sources_json=allowed_sources_json
            )
        else:
            base = self._safe_format(FINAL_SYNTHESIS_PROMPT, topic=topic, summaries_json=summaries_json)
            if allowed_sources_json:
                base += f"\n\nALLOWED SOURCES (IDs and metadata — cite ONLY these IDs):\n{allowed_sources_json}\n"
        return base + (lang_note or "")
