from __future__ import annotations
from typing import List, Optional, Literal
from pydantic import BaseModel, HttpUrl, Field


class SearchResult(BaseModel):
    source_id: str
    title: str
    url: HttpUrl
    snippet: Optional[str] = None


class FetchedDoc(BaseModel):
    source_id: str
    title: str
    url: HttpUrl
    raw_html: Optional[str] = None
    text: Optional[str] = None


class PerSourceSummary(BaseModel):
    source_id: str
    title: str
    url: HttpUrl
    key_points: List[str]
    caveats: List[str] = Field(default_factory=list)


class FinalSynthesis(BaseModel):
    topic: str
    thesis: str
    outline: List[str]
    consolidated_points: List[str]
    citations: List[PerSourceSummary]


class OutputFormat(BaseModel):
    kind: Literal["json", "markdown"] = "json"


class ResearchRequest(BaseModel):
    topic: str
    k: int = 5
    output: OutputFormat = OutputFormat()
