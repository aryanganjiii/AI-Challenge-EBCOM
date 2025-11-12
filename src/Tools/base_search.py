from __future__ import annotations
from typing import List, Protocol
from ..Core.schemas import SearchResult


class SearchClient(Protocol):
    def search(self, query: str, k: int = 5) -> List[SearchResult]:
        ...
