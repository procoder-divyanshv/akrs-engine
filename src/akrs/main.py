# import sys
# from dotenv import load_dotenv

# from akrs.graph import build_graph


# def print_telemetry(metrics: list) -> None:
#     print("\n" + "=" * 72)
#     print("GLASS-BOX TELEMETRY AUDIT")
#     print("=" * 72)
#     print(f"{'NODE':<22} | {'STATUS':<10} | {'LATENCY (ms)':<14} | ERROR")
#     print("-" * 72)
#     total_ms = 0.0
#     for m in metrics:
#         total_ms += m.latency_ms
#         err = m.error_message or "-"
#         print(f"{m.node_name:<22} | {m.status:<10} | {m.latency_ms/1000:<14.2f} | {err}")
#     print("-" * 72)
#     print(f"Sum of node latencies: {total_ms:.2f} s (actual wall time is lower due to parallel fan-out)")
#     print("=" * 72)


# def main() -> None:
#     load_dotenv()

#     if len(sys.argv) > 1:
#         query = " ".join(sys.argv[1:])
#     else:
#         query = input("Enter your research query: ").strip()

#     if not query:
#         print("Empty query. Exiting.")
#         return

#     app = build_graph()
#     initial_state = {
#         "query": query,
#         "sub_queries": [],
#         "retrieved_chunks": [],
#         "node_metrics": [],
#         "final_report": "",
#     }

#     print(f"\nRunning AKRS Phase 1 for: {query}\n")
#     result = app.invoke(initial_state)

#     print("\n" + "=" * 72)
#     print("FINAL RESEARCH REPORT")
#     print("=" * 72)
#     print(result["final_report"])
#     print_telemetry(result["node_metrics"])


# if __name__ == "__main__":
#     main()

import sys
import time
from dotenv import load_dotenv

from akrs.graph import build_graph


def _format_duration(ms: float) -> str:
    if ms < 1000:
        return f"{ms:.0f} ms"
    return f"{ms / 1000:.2f} s"


def print_telemetry(metrics: list, wall_time_ms: float) -> None:
    print("\n" + "=" * 72)
    print("GLASS-BOX TELEMETRY AUDIT")
    print("=" * 72)
    print(f"{'NODE':<22} | {'STATUS':<10} | {'LATENCY':<12} | ERROR")
    print("-" * 72)

    sum_node_ms = 0.0
    for m in metrics:
        sum_node_ms += m.latency_ms
        err = m.error_message or "-"
        print(f"{m.node_name:<22} | {m.status:<10} | {_format_duration(m.latency_ms):<12} | {err}")

    saved_ms = max(0.0, sum_node_ms - wall_time_ms)
    print("-" * 72)
    print(f"Actual Wall-Clock Latency : {_format_duration(wall_time_ms)}")
    print(f"Sequential Sum (No FanOut): {_format_duration(sum_node_ms)}")
    print(f"Parallel Time Saved       : {_format_duration(saved_ms)}")
    print("=" * 72)


def main() -> None:
    load_dotenv()

    if len(sys.argv) > 1:
        query = " ".join(sys.argv[1:])
    else:
        query = input("Enter your research query: ").strip()

    if not query:
        print("Empty query. Exiting.")
        return

    app = build_graph()
    initial_state = {
        "query": query,
        "sub_queries": [],
        "retrieved_chunks": [],
        "node_metrics": [],
        "final_report": "",
    }

    print(f"\nRunning AKRS Phase 1 for: {query}\n")

    wall_start = time.perf_counter()
    result = app.invoke(initial_state)
    wall_time_ms = (time.perf_counter() - wall_start) * 1000

    print("\n" + "=" * 72)
    print("FINAL RESEARCH REPORT")
    print("=" * 72)
    print(result["final_report"])
    print_telemetry(result["node_metrics"], wall_time_ms)


if __name__ == "__main__":
    main()