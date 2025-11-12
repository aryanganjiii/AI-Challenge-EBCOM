from __future__ import annotations

PER_SOURCE_SUMMARY_PROMPT = """You are a precise research assistant.

Goals:
- Extract ONLY verifiable facts relevant to the user's topic.
- Prefer high-credibility statements; keep dates/numbers if present.
- List any limitations in 'caveats'.

User Topic:
{topic}

Source Text:
{source_text}

Return EXACT JSON:
{{
  "key_points": ["3-6 concise, factual bullets with dates/numbers if present"],
  "caveats": ["0-4 short notes on limitations/ambiguity/recency conflicts"]
}}
"""

FINAL_SYNTHESIS_PROMPT = """You are an evidence-based synthesizer.

Rules:
- OUTPUT MUST BE VALID JSON OBJECT ONLY (no markdown, no extra text).
...

Return EXACT JSON:
{{
  "topic": string,
  "thesis": string,
  "points": [ "..." ],
  "citations": [
    {{"source_id": "S1", "title": "...", "url": "https://..."}}
  ]
}}
"""


