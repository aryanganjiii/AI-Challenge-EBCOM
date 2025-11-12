from __future__ import annotations
import argparse
from ..Core.schemas import ResearchRequest, OutputFormat
from ..Tools.composite_search import CompositeSearch
from ..LLM.gapgpt_client import GapGptClient
from ..Agents.research_agent import ResearchAgent

def main():
    parser = argparse.ArgumentParser(description="Assistant Research AI (JSON-only, Tavily→GAPGPT fallback)")
    parser.add_argument("--topic", required=True, help="Research topic")
    parser.add_argument("--k", type=int, default=5, help="Number of sources to fetch")
    args = parser.parse_args()

    req = ResearchRequest(topic=args.topic, k=args.k, output=OutputFormat(kind="json"))

    search = CompositeSearch()
    llm = GapGptClient()
    agent = ResearchAgent(search_client=search, llm=llm)

    result = agent.run(req)
    print(result)

if __name__ == "__main__":
    main()
