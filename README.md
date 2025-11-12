# AI-Challenge-EBCOM

An intelligent, **multi-stage research assistant agent** designed with modular, object-oriented architecture.  
This system automatically conducts searches, extracts relevant sources, summarizes them, and produces a **final synthesized thesis** with **real citations (URLs)**.

---

##  Features

1. **Automatic Multi-Stage Research Pipeline**
   - Topic → Web search → Source fetch → Summarization → Reasoned synthesis.
2. **Dual Search Engines**
   - Uses **Tavily (LangChain)** for fast search and **GapGPT Search** as fallback when Tavily is blocked (e.g., in Iran).
3. **Cited and Verified Output**
   - The final answer includes accurate references (`S1`, `S2`, …) mapped to real URLs.
4. **Structured JSON Result**
   - All outputs are valid `JSON`, ready for further integration or API use.
5. **Language-Aware Reasoning**
   - Automatically detects Persian/English and generates thesis in the correct language.

---

## Architecture & Design Overview

The system follows **OOP + modular design** for scalability, testability, and clarity.  
Below is the high-level structure and responsibility of each layer.

```
src/
├── Agents/
│ ├── research_agent.py → Central coordinator; orchestrates all stages (search → summarization → synthesis)
│ └── services/
│ ├── citation.py → Detects, injects, and expands inline and structured citations
│ ├── json_parser.py → Extracts valid JSON from possibly malformed LLM output
│ ├── language.py → Detects query language and adds localized synthesis hints
│ ├── prompt_renderer.py → Renders dynamic prompt templates for summarization/synthesis
│ ├── summarizer.py → Summarizes per-source documents via LLM completions
│ ├── synthesizer.py → Combines multiple summaries into one coherent, cited final thesis
│
├── Core/
│ ├── prompts.py → Core prompt templates used by all agents
│ ├── schemas.py → Typed data models (Pydantic) for requests, responses, and summaries
│ └── utils.py → Helper utilities (text cleanup, normalization, etc.)
│
├── LLM/
│ └── gapgpt_client.py → Wrapper over GAPGPT API (OpenAI-compatible) for completions and JSON outputs
│
├── Pipelines/
│ └── cli.py → CLI entry pipeline; parses arguments and runs the ResearchAgent
│
├── Tools/
│ ├── base_search.py → Abstract base class for all search tools
│ ├── composite_search.py → Meta-search manager (runs Tavily + GapGPT in hybrid/parallel mode)
│ ├── gapgpt_search.py → LLM-driven semantic search (URL suggestion via GAPGPT)
│ ├── lc_search.py → LangChain Tavily integration for structured search results
│ ├── web_fetcher.py → Fetches and cleans raw HTML text from URLs
│
├──config.py → Holds API configuration, environment variables, and constants
├── init.py → Initializes Tools package
│
├── run.py → Top-level script to run the complete research flow from CLI
├── requirements.txt → Python dependency list
└── README.md → Documentation and usage guide
```

---

##  Installation & Setup

### Prerequisites
- Python **3.9+**
- API Keys (already preconfigured in `.env`):
  - `GAPGPT_API_KEY` → used for reasoning, synthesis, and fallback search  
  - `TAVILY_API_KEY` → used for LangChain Tavily search (if available or VPN enabled)

>  **Note:**  
> Both keys are already defined inside the `.env` file shipped with the project.  
> You only need to modify them if you wish to use your own API credentials or different endpoints.

>  **Important Note (Network Access):**  
> Tavily requires VPN access in restricted regions (like Iran).  
> If Tavily is unavailable, **GapGPT automatically handles the search fallback**,  
> ensuring the agent continues to function even without VPN access.

###  Installation Steps

```bash
git clone https://github.com/<your-username>/AI-Challenge-EBCOM.git
cd AI-Challenge-EBCOM
python -m venv .venv
source .venv/bin/activate       # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

---

##  Running the Agent

You can run the research assistant via the CLI or from Python.

### **Option 1: Command-line (Recommended)**
```
python -m run --topic "چرا اسب تک شاخ نداریم؟" --k 6
```

### **Option 2: Direct call from Python**
```python
from src.Core.schemas import ResearchRequest, OutputFormat
from src.Tools.composite_search import CompositeSearch
from src.LLM.gapgpt_client import GapGptClient
from src.Agents.research_agent import ResearchAgent

req = ResearchRequest(topic="چرا اسب تک شاخ نداریم؟", k=6, output=OutputFormat(kind="json"))
agent = ResearchAgent(search_client=CompositeSearch(), llm=GapGptClient())
print(agent.run(req))
```
>  **Note:** 
> You only need to change the text inside the **Topic** parameter to ask a new research question.
All other parameters are automatically configured (search engine selection, output format, and LLM integration).
---

##  Sample Input & Output

### Input:
```json
{
  "topic": "چرا اسب تک شاخ نداریم؟",
  "k": 6
}
```

### Output:
```json
{
  "topic": "چرا اسب تک شاخ نداریم؟",
  "thesis": "اسب تک شاخ موجودی افسانه‌ای است که در فرهنگ‌ها و داستان‌های مختلف به آن اشاره شده است، اما شواهد علمی وجود واقعی آن را تأیید نمی‌کند. [S1, S2, S4]. اسب تک شاخ در بسیاری از افسانه‌ها و داستان‌های تاریخی به عنوان موجودی جادویی و نماد پاکی و قدرت توصیف شده است [S6].. هیچ شواهد علمی یا فسیل‌های معتبر برای اثبات وجود واقعی اسب تک شاخ ارائه نشده است [S5].. برخی از حیوانات مانند کرگدن‌ها ممکن است الهام‌بخش افسانه‌های مربوط به اسب تک شاخ بوده باشند [S6].. در فرهنگ‌های مختلف، اسب تک شاخ به عنوان نماد معنوی و جادویی شناخته می‌شود، اما این موجود بیشتر جنبه افسانه‌ای دارد [S4].",
  "points": [
    "اسب تک شاخ در بسیاری از افسانه‌ها و داستان‌های تاریخی به عنوان موجودی جادویی و نماد پاکی و قدرت توصیف شده است [S6].",
    "هیچ شواهد علمی یا فسیل‌های معتبر برای اثبات وجود واقعی اسب تک شاخ ارائه نشده است [S5].",
    "برخی از حیوانات مانند کرگدن‌ها ممکن است الهام‌بخش افسانه‌های مربوط به اسب تک شاخ بوده باشند [S6].",
    "در فرهنگ‌های مختلف، اسب تک شاخ به عنوان نماد معنوی و جادویی شناخته می‌شود، اما این موجود بیشتر جنبه افسانه‌ای دارد [S4]."
  ],
  "citations": [
    {
      "source_id": "S1",
      "title": "آیا اسب تک شاخ وجود دارد - فروشگاه اسب و لوازم سوارکاری",
      "url": "https://horse.ir/%D8%A2%DB%8C%D8%A7-%D8%A7%D8%B3%D8%A8-%D8%AA%DA%A9-%D8%B4%D8%A7%D8%AE-%D9%88%D8%AC%D9%88%D8%AF-%D8%AF%D8%A7%D8%B1%D8%AF/"
    },
    {
      "source_id": "S5",
      "title": "کشف فسیل‌های باستانی تک‌شاخ - فرارو",
      "url": "https://fararu.com/fa/news/602889/%DA%A9%D8%B4%D9%81-%D9%81%D8%B3%DB%8C%D9%84-%D9%87%D8%A7%DB%8C-%D8%A8%D8%A7%D8%B3%D8%AA%D8%A7%D9%86%DB%8C-%D8%AA%DA%A9-%D8%B4%D8%A7%D8%AE"
    },
    {
      "source_id": "S6",
      "title": "تک‌شاخ - ویکی‌پدیا، دانشنامهٔ آزاد",
      "url": "https://fa.wikipedia.org/wiki/%D8%AA%DA%A9%E2%80%8C%D8%B4%D8%A7%D8%AE"
    },
    {
      "source_id": "S4",
      "title": "یونیکورن یا همون تک شاخ چیه؟ - پینکالا",
      "url": "https://pinkala.ir/%DB%8C%D9%88%D9%86%DB%8C%DA%A9%D9%88%D8%B1%D9%86-%DB%8C%D8%A7-%D9%87%D9%85%D9%88%D9%86-%D8%AA%DA%A9-%D8%B4%D8%A7%D8%AE-%DA%86%DB%8C%D9%87%D8%9F/"
    },
    {
      "source_id": "S2",
      "title": "اسب تک شاخ واقعا وجود دارد! - مجله دلتا",
      "url": "https://mag.delta.ir/531158/is-the-unicorn-real/"
    }
  ]
}

```

---

##  Key Design Decisions

| Area | Decision | Reason |
|------|-----------|--------|
| **Architecture** | Full **OOP & modularization** | Improves readability, testability, and scalability |
| **Search** | Hybrid (Tavily + GapGPT fallback) | Works with and without VPN; ensures coverage |
| **Prompt System** | Centralized dynamic prompt rendering | Easier prompt optimization and localization |
| **Error Handling** | Robust JSON parser + repair retries | Prevents LLM hallucination crashes |
| **Citations** | Auto-injection + ID linking + URL binding | Ensures real, traceable citations |
| **Output** | JSON-only standardized schema | Easy downstream integration |

---

##  Performance Improvements (Ideas for Speed)

1. **Parallel Source Fetch & Summarization**  
   → Using `ThreadPoolExecutor` for fetching pages and summarizing sources concurrently.

2. **Caching Repeated Queries**  
   → Implement a lightweight Redis or in-memory cache layer for repeated topics.

3. **Asynchronous LLM Calls**  
   → Convert summarization & synthesis stages to async (e.g., `asyncio.gather`) for better I/O efficiency.

---

##  Development Effort

| Task | Estimated Time  |
|------|-----------------|
| Architecture Design & Class Planning | 1.5 hrs         |
| Search Integration (Tavily + GapGPT) | 1.0 hr          |
| LLM Integration & Prompt Engineering | 1.0 hr          |
| Synthesis, Citation & JSON Parser | 0.8 hr          |
| Testing & Debugging | 0.5 hr          |
| **Total:** | **≈ 4.8 hours** |

---

## Notes

- The system is fully modular: you can plug in another LLM or search provider without code refactoring.
- Tavily requires VPN access in restricted regions; GapGPT handles  fallback automatically.
- All outputs are **structured JSON**, never free-form text.

---

**Author:** *Aryan Ganji*  
**Time Invested:** *4.8 hours total (design + implementation + testing)*
