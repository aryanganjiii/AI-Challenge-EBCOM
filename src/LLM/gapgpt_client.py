from __future__ import annotations
from openai import OpenAI
from ..config import CONFIG

class GapGptClient:
    def __init__(self, api_key: str | None = None, base_url: str | None = None, model: str | None = None):
        self.api_key = api_key or CONFIG.llm.api_key
        self.base_url = base_url or CONFIG.llm.base_url
        self.model = model or CONFIG.llm.model
        if not self.api_key:
            raise ValueError("GAPGPT_API_KEY is required")
        self.client = OpenAI(api_key=self.api_key, base_url=self.base_url)

    def complete_json(self, prompt: str, temperature: float | None = None, max_tokens: int | None = None) -> str:
        kwargs = dict(
            model=self.model,
            messages=[
                {"role": "system", "content": "Return VALID JSON only. No prose, no markdown."},
                {"role": "user", "content": prompt},
            ],
            temperature=temperature if temperature is not None else CONFIG.llm.temperature,
            max_tokens=max_tokens if max_tokens is not None else CONFIG.llm.max_tokens,
        )
        try:
            kwargs["response_format"] = {"type": "json_object"}
        except Exception:
            pass
        try:
            resp = self.client.chat.completions.create(**kwargs)
        except Exception:
            kwargs.pop("response_format", None)
            resp = self.client.chat.completions.create(**kwargs)
        return resp.choices[0].message.content or ""

    def complete_markdown(self, prompt: str, temperature: float | None = None, max_tokens: int | None = None) -> str:
        resp = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": "Return clean Markdown."},
                {"role": "user", "content": prompt},
            ],
            temperature=temperature if temperature is not None else CONFIG.llm.temperature,
            max_tokens=max_tokens if max_tokens is not None else CONFIG.llm.max_tokens,
        )
        return resp.choices[0].message.content or ""
