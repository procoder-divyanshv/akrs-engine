from typing import TypedDict, Literal, Annotated
from pydantic import BaseModel, Field
import operator

class SourceChunk(BaseModel):
    source_id: str
    source_type: Literal["LOCAL", "WEB", "ARXIV"]
    reference: str
    content: str

class NodeMetric(BaseModel):
    node_name: str
    status: Literal["ok", "partial", "failed"]
    latency_ms: float
    error_message: str | None = None

class AKRSState(TypedDict):
    query: str
    sub_queries: list[str]
    retrieved_chunks: Annotated[list[SourceChunk], operator.add]
    node_metrics: Annotated[list[NodeMetric], operator.add]
    final_report: str
