from __future__ import annotations
from src.Core.schemas import ResearchRequest, OutputFormat
from src.Tools.composite_search import CompositeSearch
from src.LLM.gapgpt_client import GapGptClient
from src.Agents.research_agent import ResearchAgent

def run(topic: str = "چرا اسب تک شاخ نداریم؟"):
    req = ResearchRequest(topic=topic, k=6, output=OutputFormat(kind="json"))
    agent = ResearchAgent(search_client=CompositeSearch(), llm=GapGptClient())
    print(agent.run(req))

if __name__ == "__main__":
    run()
