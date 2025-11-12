from __future__ import annotations
import re, json, math
from typing import List, Dict, Set
from ...Core.schemas import PerSourceSummary


class CitationService:
    @staticmethod
    def find_ids_in_text(s: str) -> Set[str]:
        cited: Set[str] = set()
        if not s:
            return cited
        for m in re.findall(r"\[([^\]]+)\]", s):
            for token in re.split(r"[,\s]+", m.strip()):
                t = token.strip()
                if re.fullmatch(r"S\d+", t):
                    cited.add(t)
        return cited

    def find_ids(self, thesis: str, points: List[str]) -> Set[str]:
        used = set() | self.find_ids_in_text(thesis or "")
        for p in points or []:
            used |= self.find_ids_in_text(p or "")
        return used

    @staticmethod
    def word_count(s: str) -> int:
        return len([w for w in (s or "").split() if w.strip()])

    def ensure_thesis_length(self, thesis: str, points: List[str],
                             min_words: int = 120, max_words: int = 220) -> str:
        wc = self.word_count(thesis)
        if wc >= min_words:
            return thesis if wc <= max_words else thesis
        extended = thesis.rstrip().rstrip(".")
        for p in points:
            if self.word_count(p) >= 10:
                extended = (extended + ". " + p).strip()
                if self.word_count(extended) >= min_words:
                    break
        return extended

    def ensure_thesis_has_citation(self, thesis: str, used_ids: Set[str], min_ids: int = 3) -> str:
        present = self.find_ids_in_text(thesis)
        if len(present) >= min_ids or not used_ids:
            return thesis
        need = max(0, min_ids - len(present))
        inject = [s for s in sorted(used_ids) if s not in present][:need]
        return thesis.rstrip() + ((" [" + ", ".join(inject) + "]") if inject else "")

    @staticmethod
    def build_allowed(per_source: List[PerSourceSummary]) -> List[Dict[str, str]]:
        return [{"source_id": s.source_id, "title": s.title, "url": str(s.url)} for s in per_source]

    @staticmethod
    def compact_summaries(per_source: List[PerSourceSummary], max_chars: int = 8000) -> str:
        blobs, used = [], 0
        for s in per_source:
            d = s.model_dump(mode="json")
            d["key_points"] = (d.get("key_points") or [])[:5]
            txt = json.dumps(d, ensure_ascii=False)
            if used + len(txt) > max_chars:
                break
            blobs.append(d); used += len(txt)
        return json.dumps(blobs, ensure_ascii=False)

    @staticmethod
    def _append_citation(text: str, ids: List[str]) -> str:
        if re.search(r"\[S\d+(?:[,\s]*S\d+)*\]", text or ""):
            return text
        return (text.rstrip() + ((" [" + ", ".join(ids) + "]") if ids else "")).strip()

    def ensure_inline(self, thesis: str, points: List[str], per_source: List[PerSourceSummary], max_ids: int = 3):
        used = self.find_ids(thesis, points)
        if used:
            return thesis, points, used
        fallback_ids = [s.source_id for s in per_source][:max_ids]
        thesis2 = self._append_citation(thesis, fallback_ids)
        points2 = list(points)
        if points2:
            points2[0] = self._append_citation(points2[0], fallback_ids[:1])
            if len(points2) > 1:
                points2[1] = self._append_citation(points2[1], fallback_ids[1:2])
        used2 = self.find_ids(thesis2, points2)
        return thesis2, points2, used2

    @staticmethod
    def _tokens(s: str) -> List[str]:
        toks = re.findall(r"[a-zA-Z\u0600-\u06FF]+", (s or "").lower())
        return [t for t in toks if len(t) >= 3]

    def _dynamic_stopwords(self, topic: str, allowed_sources: List[Dict[str, str]]) -> Set[str]:
        docs = [topic] + [a.get("title", "") for a in allowed_sources]
        N = max(1, len(docs))
        thresh = 0.6
        df: Dict[str, int] = {}
        for d in docs:
            seen = set(self._tokens(d))
            for w in seen:
                df[w] = df.get(w, 0) + 1
        stop: Set[str] = {w for w, c in df.items() if c / N >= thresh}
        return stop

    def _keywords(self, s: str, stop: Set[str]) -> List[str]:
        return [w for w in self._tokens(s) if w not in stop]

    def rank_sources_by_topic(self, topic: str, allowed_sources: List[Dict[str, str]]) -> List[str]:
        from collections import Counter
        stop = self._dynamic_stopwords(topic, allowed_sources)
        kw_topic = Counter(self._keywords(topic, stop))
        scored = []
        for a in allowed_sources:
            title_kw = Counter(self._keywords(a.get("title", ""), stop))
            score = sum((kw_topic & title_kw).values())
            scored.append((score, a["source_id"]))
        scored.sort(key=lambda x: (-x[0], x[1]))
        return [sid for _, sid in scored]

    def expand_citations(self, used_ids: Set[str], allowed_sources: List[Dict[str, str]],
                         topic: str, min_total: int = 5, max_total: int = 8) -> List[str]:

        want = max_total if len(used_ids) >= min_total else min_total
        order = self.rank_sources_by_topic(topic, allowed_sources)
        pool = [sid for sid in order if sid not in used_ids] + \
               [a["source_id"] for a in allowed_sources if a["source_id"] not in used_ids]
        target = list(used_ids)
        for sid in pool:
            if sid not in target:
                target.append(sid)
            if len(target) >= want:
                break
        return target[:want]

    def distribute_missing_citations(self, points: List[str], target_ids: List[str]) -> List[str]:
        out = list(points)
        it = iter(target_ids)
        for i, p in enumerate(out):
            if not self.find_ids_in_text(p):
                try:
                    sid = next(it)
                    out[i] = p.rstrip() + f" [{sid}]"
                except StopIteration:
                    break
        return out
