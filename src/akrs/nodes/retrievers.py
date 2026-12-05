import os
import time
from pathlib import Path

import arxiv
from ddgs import DDGS
from langchain_community.document_loaders import PyPDFLoader
from langchain_community.vectorstores import FAISS
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

from akrs.cache import get_cached, set_cached
from akrs.state import AKRSState, NodeMetric, SourceChunk

PDF_DIR = Path("data/pdfs")
FAISS_DIR = Path("data/faiss_index")


def _get_embeddings() -> GoogleGenerativeAIEmbeddings:
    # Agar model name 404 de toh Google AI Studio docs mein latest embedding model verify kar lena
    return GoogleGenerativeAIEmbeddings(
        model="models/gemini-embedding-001",
        google_api_key=os.getenv("gemini"),
    )


def _load_or_build_faiss() -> FAISS | None:
    embeddings = _get_embeddings()
    if (FAISS_DIR / "index.faiss").exists():
        return FAISS.load_local(
            str(FAISS_DIR), embeddings, allow_dangerous_deserialization=True
        )

    pdf_files = list(PDF_DIR.glob("*.pdf"))
    if not pdf_files:
        return None

    docs = []
    for pdf_path in pdf_files:
        loader = PyPDFLoader(str(pdf_path))
        loaded = loader.load()
        for doc in loaded:
            doc.metadata["source_file"] = pdf_path.name
        docs.extend(loaded)

    splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=120)
    splits = splitter.split_documents(docs)

    FAISS_DIR.mkdir(parents=True, exist_ok=True)
    vectorstore = FAISS.from_documents(splits, embeddings)
    vectorstore.save_local(str(FAISS_DIR))
    return vectorstore


def local_pdf_rag(state: AKRSState) -> dict:
    start = time.perf_counter()
    chunks: list[SourceChunk] = []
    queries = state.get("sub_queries") or [state["query"]]

    try:
        vectorstore = _load_or_build_faiss()
        if vectorstore is None:
            latency = round((time.perf_counter() - start) * 1000, 2)
            return {
                "retrieved_chunks": [],
                "node_metrics": [
                    NodeMetric(
                        node_name="local_pdf_rag",
                        status="partial",
                        latency_ms=latency,
                        error_message="No PDFs found in data/pdfs/",
                    )
                ],
            }

        seen = set()
        idx = 1
        for q in queries[:3]:
            results = vectorstore.similarity_search(q, k=2)
            for doc in results:
                content = doc.page_content.strip()
                if content in seen:
                    continue
                seen.add(content)
                filename = doc.metadata.get("source_file", "unknown.pdf")
                page = doc.metadata.get("page", 0) + 1
                chunks.append(
                    SourceChunk(
                        source_id=f"LOCAL_{idx}",
                        source_type="LOCAL",
                        reference=f"{filename}, p.{page}",
                        content=content,
                    )
                )
                idx += 1

        latency = round((time.perf_counter() - start) * 1000, 2)
        return {
            "retrieved_chunks": chunks,
            "node_metrics": [
                NodeMetric(
                    node_name="local_pdf_rag",
                    status="ok" if chunks else "partial",
                    latency_ms=latency,
                )
            ],
        }
    except Exception as e:
        latency = round((time.perf_counter() - start) * 1000, 2)
        return {
            "retrieved_chunks": [],
            "node_metrics": [
                NodeMetric(
                    node_name="local_pdf_rag",
                    status="failed",
                    latency_ms=latency,
                    error_message=str(e),
                )
            ],
        }


def web_search(state: AKRSState) -> dict:
    start = time.perf_counter()
    chunks: list[SourceChunk] = []
    queries = state.get("sub_queries") or [state["query"]]

    try:
        idx = 1
        for q in queries[:2]:
            cached = get_cached("web", q)
            if cached is None:
                with DDGS() as ddgs:
                    cached = list(ddgs.text(q, max_results=3))
                set_cached("web", q, cached)

            for item in cached:
                body = (item.get("body") or "").strip()
                url = item.get("href") or "unknown_url"
                title = item.get("title") or ""
                if not body:
                    continue
                chunks.append(
                    SourceChunk(
                        source_id=f"WEB_{idx}",
                        source_type="WEB",
                        reference=url,
                        content=f"{title}\n{body}".strip(),
                    )
                )
                idx += 1

        latency = round((time.perf_counter() - start) * 1000, 2)
        return {
            "retrieved_chunks": chunks,
            "node_metrics": [
                NodeMetric(
                    node_name="web_search",
                    status="ok" if chunks else "partial",
                    latency_ms=latency,
                )
            ],
        }
    except Exception as e:
        latency = round((time.perf_counter() - start) * 1000, 2)
        return {
            "retrieved_chunks": [],
            "node_metrics": [
                NodeMetric(
                    node_name="web_search",
                    status="failed",
                    latency_ms=latency,
                    error_message=str(e),
                )
            ],
        }


def arxiv_search(state: AKRSState) -> dict:
    start = time.perf_counter()
    chunks: list[SourceChunk] = []
    queries = state.get("sub_queries") or [state["query"]]

    try:
        idx = 1
        client = arxiv.Client()
        for q in queries[:2]:
            cached = get_cached("arxiv", q)
            if cached is None:
                search = arxiv.Search(
                    query=q,
                    max_results=2,
                    sort_by=arxiv.SortCriterion.Relevance,
                )
                cached = [
                    {
                        "title": r.title,
                        "url": r.entry_id,
                        "summary": r.summary.replace("\n", " ").strip(),
                    }
                    for r in client.results(search)
                ]
                set_cached("arxiv", q, cached)

            for paper in cached:
                chunks.append(
                    SourceChunk(
                        source_id=f"ARXIV_{idx}",
                        source_type="ARXIV",
                        reference=paper["url"],
                        content=f"{paper['title']}\n{paper['summary']}",
                    )
                )
                idx += 1

        latency = round((time.perf_counter() - start) * 1000, 2)
        return {
            "retrieved_chunks": chunks,
            "node_metrics": [
                NodeMetric(
                    node_name="arxiv_search",
                    status="ok" if chunks else "partial",
                    latency_ms=latency,
                )
            ],
        }
    except Exception as e:
        latency = round((time.perf_counter() - start) * 1000, 2)
        return {
            "retrieved_chunks": [],
            "node_metrics": [
                NodeMetric(
                    node_name="arxiv_search",
                    status="failed",
                    latency_ms=latency,
                    error_message=str(e),
                )
            ],
        }