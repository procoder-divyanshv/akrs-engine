import os
from langchain_openai import ChatOpenAI
from pydantic import BaseModel
import time 

from akrs.state import AKRSState, NodeMetric


class SearchPlan(BaseModel):
    sub_queries: list[str]


def query_planner(state: AKRSState)->dict:
    start = time.perf_counter()
    llm = ChatOpenAI(
        model= os.getenv("model", "openrouter/free"),
        api_key= os.getenv("openrouter"),
        base_url = "https://openrouter.ai/api/v1")
    structured_llm = llm.with_structured_output(SearchPlan)

    try:
        prompt=f"The user query is : {state["query"]}.\nSplit the user query in to 3 distint sub-queries."
        llm_sub_queries = structured_llm.invoke(prompt)
        latency = round((time.perf_counter() - start) * 1000, 2)
        return {
            "sub_queries" : llm_sub_queries.sub_queries,
            "node_metrics": [NodeMetric(node_name = "query_planner", status = "ok", latency_ms =latency)]
            }
    except Exception as err:
        latency = round((time.perf_counter()-start) * 1000, 2)

        
        return {
            "sub_queries":[state["query"]],
            "node_metrics": [NodeMetric(node_name= "query_planner", status = "failed", latency_ms = latency, error_message= str(err))]

        }