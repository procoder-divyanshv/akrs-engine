from langgraph.graph import START, END, StateGraph
from akrs.nodes.planner import query_planner
from akrs.nodes.retrievers import arxiv_search, local_pdf_rag, web_search
from akrs.nodes.synthesizer import report_synthesizer
from akrs.state import AKRSState


def build_graph():
    graph = StateGraph(AKRSState)
    nodes_list = [
        (query_planner, "query_planner"),
        (local_pdf_rag, "local_pdf_rag"),
        (web_search, "web_search"),
        (arxiv_search,"arxiv_search"),
        (report_synthesizer, "report_synthesizer")
        ]

    for node_func, node_name in nodes_list:
        graph.add_node(node_name, node_func)

    edges_list = [
        (START, "query_planner"),
        ("query_planner", "local_pdf_rag"),
        ("query_planner", "web_search"),
        ("query_planner", "arxiv_search"),
        ("local_pdf_rag", "report_synthesizer"),
        ("web_search","report_synthesizer"),
        ("arxiv_search","report_synthesizer"),

        ("report_synthesizer", END)

    ]
    for start, end in edges_list:
        graph.add_edge(start, end)

    workflow = graph.compile()
    return workflow