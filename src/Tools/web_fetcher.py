from __future__ import annotations
import requests
from tenacity import retry, stop_after_attempt, wait_exponential
from ..Core.schemas import FetchedDoc, SearchResult
from ..Core.utils import html_to_text

@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8))
def fetch_url(url: str, timeout: int = 20) -> str:
    headers = {
        "User-Agent": "AssistantResearchAI/1.0 (local-mode)"
    }
    r = requests.get(url, headers=headers, timeout=timeout)
    r.raise_for_status()
    return r.text

def fetch_and_extract(result: SearchResult, timeout: int = 20) -> FetchedDoc:
    try:
        html = fetch_url(str(result.url), timeout=timeout)
        text = html_to_text(html)
    except Exception:
        html = None
        text = None
    return FetchedDoc(
        source_id=result.source_id,
        title=result.title,
        url=result.url,
        raw_html=html,
        text=text,
    )
