# AKRS — Agentic Knowledge Research System

> **An observable, parallel multi-source research engine built with LangGraph, Hybrid RAG, Pydantic validation, and Glass-Box Telemetry.**

AKRS orchestrates structured technical and academic research across private local PDF libraries (FAISS), live web search (DuckDuckGo), and scholarly literature (ArXiv). Every execution is instrumented with per-node latency and reliability auditing, hardened against prompt injection via XML source sandboxing, and engineered to run cleanly on resource-constrained local hardware without heavy local PyTorch dependencies.

---

## Architecture (Phase 1: Parallel Hybrid RAG Core)

```mermaid
flowchart TD
    START([User Research Query]) --> PLANNER["query_planner<br/>Structured Query Decomposition"]

    PLANNER -->|Parallel Fan-Out| LOCAL["local_pdf_rag<br/>FAISS + Gemini Embeddings"]
    PLANNER -->|Parallel Fan-Out| WEB["web_search<br/>DuckDuckGo + Disk Cache"]
    PLANNER -->|Parallel Fan-Out| ARXIV["arxiv_search<br/>ArXiv API + Disk Cache"]

    LOCAL -->|Annotated State Reducer| SYNTH["report_synthesizer<br/>XML Sandboxed Grounded Synthesis"]
    WEB -->|Annotated State Reducer| SYNTH
    ARXIV -->|Annotated State Reducer| SYNTH

    SYNTH --> END([Cited Research Report +<br/>Glass-Box Telemetry Audit])
```

### Core Engineering Pillars

* **Parallel Fan-Out / Fan-In Orchestration:** LangGraph dispatches `local_pdf_rag`, `web_search`, and `arxiv_search` concurrently after query decomposition, merging retrieved `SourceChunk` lists and `NodeMetric` logs safely via `Annotated[..., operator.add]` state reducers.
* **Runtime Schema Enforcement:** All inter-node payloads (`SourceChunk`, `NodeMetric`, `SearchPlan`) are validated at runtime using Pydantic v2 models, guaranteeing strict typing and zero-friction JSON serialization.
* **Prompt-Injection Sandboxing:** Retrieved external chunks are sanitized with `html.escape()` and enclosed inside `<source id="..." type="..." ref="...">` XML boundaries so untrusted web or document text is strictly treated as data rather than executable instructions.
* **Graceful Degradation & Transparent Coverage:** Retriever failures (rate limits, missing directories, empty results) are captured in `NodeMetric` without crashing the pipeline, and missing coverage is automatically surfaced in a dedicated **Coverage Notes** section of the final report.
* **Glass-Box Observability:** Every run outputs a per-node health and latency table comparing actual wall-clock execution time against sequential execution time.
* **Lightweight Footprint:** Offloads embeddings (`models/gemini-embedding-001`) and LLM inference (OpenRouter) to free-tier APIs with SHA-256 disk caching, keeping local CPU/RAM overhead minimal.

---

## Project Structure

```text
akrs-engine/
├── data/
│   ├── pdfs/                  # Drop local PDF documents here for FAISS indexing
│   ├── faiss_index/           # Auto-generated local vector store (gitignored)
│   └── cache/                 # SHA-256 disk cache for external API calls (gitignored)
├── docs/                      # Architecture notes and phase specs
├── evals/                     # Benchmark datasets and evaluation logs
├── src/
│   └── akrs/
│       ├── nodes/
│       │   ├── planner.py     # LLM query decomposition into targeted sub-queries
│       │   ├── retrievers.py  # Parallel FAISS, DuckDuckGo, and ArXiv retrievers
│       │   └── synthesizer.py # XML-sandboxed report generation with inline citations
│       ├── cache.py           # Deterministic SHA-256 JSON disk cache
│       ├── graph.py           # LangGraph StateGraph wiring and compilation
│       ├── main.py            # CLI entrypoint and Glass-Box telemetry printer
│       └── state.py           # TypedDict graph state & Pydantic v2 domain models
├── .env.example               # Environment variable template
├── pyproject.toml             # Package metadata, CLI script, and dependencies
└── uv.lock                    # Reproducible dependency lockfile
```

---

## Quickstart

### 1. Prerequisites
* Python `3.12+`
* [`uv`](https://docs.astral.sh/uv/) package manager
* Free API keys for [OpenRouter](https://openrouter.ai/) and [Google AI Studio (Gemini)](https://aistudio.google.com/)

### 2. Installation

```bash
git clone [https://github.com/procoder-divyanshv/akrs-engine.git](https://github.com/procoder-divyanshv/akrs-engine.git)
cd akrs-engine
uv sync
```

### 3. Configure Environment Variables

```bash
cp .env.example .env
```

Update `.env` with your API keys:

```env
OPENROUTER_API_KEY=your_openrouter_api_key_here
OPENROUTER_MODEL=openrouter/free
GEMINI_API_KEY=your_gemini_api_key_here
```

### 4. Run a Research Query

Place any PDFs you want indexed inside `data/pdfs/` (a sample technical brief is included out of the box), then execute:

```bash
uv run akrs "Compare local RAG with web search in agentic workflows"
```

---

## Example Output & Telemetry

Every execution produces a structured Markdown report with inline source tags (`[LOCAL: file, p.X]`, `[WEB: WEB_1]`, `[ARXIV: ARXIV_1]`), explicit **Coverage Notes**, **References**, and a **Glass-Box Telemetry Audit**:

```text
========================================================================
GLASS-BOX TELEMETRY AUDIT
========================================================================
NODE                   | STATUS     | LATENCY      | ERROR
------------------------------------------------------------------------
query_planner          | ok         | 2.41 s       | -
arxiv_search           | ok         | 14.57 s      | -
local_pdf_rag          | ok         | 2.63 s       | -
web_search             | ok         | 3.58 s       | -
report_synthesizer     | ok         | 15.08 s      | -
------------------------------------------------------------------------
Actual Wall-Clock Latency : 32.07 s
Sequential Sum (No FanOut): 38.26 s
Parallel Time Saved       : 6.19 s
========================================================================
```

---

## Engineering Roadmap

- [x] **Phase 1 — Parallel Hybrid RAG Core:** Query planner, concurrent FAISS/Web/ArXiv retrievers, XML-sandboxed synthesis, disk caching, and per-node telemetry.
- [ ] **Phase 2 — Adaptive Routing & Reflection Loop:** Intent classification router (`LOCAL_ONLY`, `WEB_SEARCH`, `DEEP_RESEARCH`) for selective fan-out and a `quality_grader` self-critique loop.
- [ ] **Phase 3 — Hybrid Lexical + Semantic Retrieval & Reranking:** BM25 + FAISS Reciprocal Rank Fusion (RRF) and cross-encoder/API reranking.
- [ ] **Phase 4 — Checkpointing & Human-in-the-Loop:** Persistent SQLite/Postgres state checkpoints and interactive query approval.
- [ ] **Phase 5 — Automated Evaluation Harness:** Citation faithfulness, recall, and latency regression benchmarks in `evals/`.
- [ ] **Phase 6 — FastAPI Service & Streaming UI:** Production REST/SSE endpoints with live node-by-node telemetry streaming.

---

## License

Distributed under the MIT License. See `LICENSE` for more information.