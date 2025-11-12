from __future__ import annotations
import os
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()


class LLMConfig(BaseModel):
    api_key: str = os.getenv("GAPGPT_API_KEY", "")
    base_url: str = os.getenv("GAPGPT_BASE_URL", "https://api.gapgpt.app/v1")
    model: str = os.getenv("GAPGPT_MODEL", "gpt-4o")
    max_tokens: int = int(os.getenv("MAX_TOKENS", "1200"))
    temperature: float = float(os.getenv("TEMPERATURE", "0.2"))


class SearchConfig(BaseModel):
    tavily_api_key: str = os.getenv("TAVILY_API_KEY", "")


class RuntimeConfig(BaseModel):
    request_timeout: int = int(os.getenv("REQUEST_TIMEOUT", "20"))


class AppConfig(BaseModel):
    llm: LLMConfig = LLMConfig()
    search: SearchConfig = SearchConfig()
    runtime: RuntimeConfig = RuntimeConfig()


CONFIG = AppConfig()
