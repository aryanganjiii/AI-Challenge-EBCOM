from __future__ import annotations
import json, re
from ...LLM.gapgpt_client import GapGptClient

_CODE_FENCE = re.compile(r"```(?:json)?\s*({.*?})\s*```", re.DOTALL)

class JsonParser:
    def __init__(self, llm: GapGptClient):
        self.llm = llm

    @staticmethod
    def extract_first_object(text: str) -> str:
        if not text: return ""
        i = text.find("{")
        if i == -1: return text.strip()
        depth = 0
        for j, ch in enumerate(text[i:], start=i):
            if ch == "{": depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return text[i:j+1].strip()
        return text.strip()

    @staticmethod
    def loads_relaxed(s: str):
        obj = json.loads(s)
        if isinstance(obj, str):
            try:
                return json.loads(obj)
            except Exception:
                return obj
        return obj

    def try_parse(self, raw: str) -> dict | None:
        m = _CODE_FENCE.search(raw or "")
        if m:
            try:
                d = self.loads_relaxed(m.group(1).strip())
                if isinstance(d, dict): return d
            except Exception:
                pass
        try:
            d = self.loads_relaxed(self.extract_first_object(raw))
            if isinstance(d, dict): return d
        except Exception:
            pass
        for m2 in re.finditer(r"{.*}", raw or "", re.DOTALL):
            try:
                d = self.loads_relaxed(m2.group(0))
                if isinstance(d, dict): return d
            except Exception:
                continue
        return None

    def repair_once(self, raw_output: str) -> dict | None:
        fixer = (
            "You MUST return a VALID JSON object ONLY with these keys:\n"
            '{\n'
            '  "topic": string,\n'
            '  "thesis": string,\n'
            '  "points": [string, ...],\n'
            '  "citations": [{"source_id":"S1","title":"...","url":"https://..."}]\n'
            '}\n'
            "No prose. No markdown. If the previous output was malformed, fix it to match the schema.\n\n"
            "Previous output:\n" + raw_output
        )
        try:
            repaired = self.llm.complete_json(fixer)
            return self.try_parse(repaired)
        except Exception:
            return None
