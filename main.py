import sys
import argparse
from pathlib import Path
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.markdown import Markdown

from src.rag_system.workflow import RAGWorkflow
from src.rag_system.evaluator import BENCHMARK_TEST_SUITE, RAGEvaluator, evaluate_retrieval_hit_rate, evaluate_groundedness
from src.rag_system.config import get_gemini_api_key

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

console = Console(record=True)
DOCS_DIR = Path(__file__).resolve().parent / "docs"
SCREENSHOTS_DIR = DOCS_DIR / "screenshots"


def print_banner():
    console.print(
        Panel.fit(
            "[bold cyan]LangGraph & Gemini Multi-Agent RAG System[/bold cyan]\n"
            "[dim]Data Retriever Agent (Local BM25) -> Report Generator Agent (Gemini LLM)[/dim]",
            border_style="cyan"
        )
    )


def run_single_query(workflow: RAGWorkflow, query: str, export_svg_name: str | None = None) -> dict:
    """Execute pipeline for a single query and render rich visual output."""
    if export_svg_name:
        console.clear()
        print_banner()

    console.print(f"\n[bold yellow]🔷 User Query:[/bold yellow] [bold white]{query}[/bold white]")

    with console.status("[bold green]Executing LangGraph multi-agent pipeline...", spinner="dots"):
        state = workflow.run(query)

    retrieved_chunks = state.get("retrieved_chunks", [])
    telemetry = state.get("telemetry", {})
    final_report = state.get("final_report", "")

    # Display Agent 1 (Data Retriever) Trace
    retriever_table = Table(title="🔍 Agent 1: Data Retriever (Local BM25 Engine)", border_style="blue")
    retriever_table.add_column("Chunk ID", style="dim", width=12)
    retriever_table.add_column("Section Title", style="bold")
    retriever_table.add_column("BM25 Score", justify="right", style="green")

    if not retrieved_chunks:
        retriever_table.add_row("N/A", "[italic red]No relevant sections found[/italic red]", "0.0000")
    else:
        for chunk in retrieved_chunks:
            retriever_table.add_row(
                chunk.get("chunk_id", ""),
                chunk.get("section_title", ""),
                f"{chunk.get('bm25_score', 0.0):.4f}"
            )

    console.print(retriever_table)
    console.print(
        f"[dim]⚡ Retrieval Latency: {telemetry.get('retrieval_latency_ms', 0.0):.2f} ms | Chunks Retrieved: {len(retrieved_chunks)}[/dim]\n"
    )

    # Display Agent 2 (Report Generator) Trace
    console.print(
        Panel(
            Markdown(final_report),
            title="📝 Agent 2: Report Generator Output (Gemini LLM)",
            border_style="magenta",
            subtitle=f"[dim]Gemini Latency: {telemetry.get('llm_latency_sec', 0.0):.2f} s | Words: {telemetry.get('report_word_count', 0)}[/dim]"
        )
    )

    if export_svg_name:
        SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
        svg_file = SCREENSHOTS_DIR / f"{export_svg_name}.svg"
        console.save_svg(str(svg_file), title=f"RAG System Output - {query}")
        console.print(f"[bold green]✓ Exported SVG Terminal Screenshot:[/bold green] [underline]{svg_file}[/underline]")

    return state


def run_benchmark_and_artifacts(workflow: RAGWorkflow):
    """Run full benchmark suite and generate submission artifacts under docs/."""
    console.print("\n[bold green]🚀 Running Benchmark Suite & Generating Submission Artifacts...[/bold green]\n")

    results = []
    for idx, test_case in enumerate(BENCHMARK_TEST_SUITE, 1):
        query = test_case["query"]
        console.print(f"[bold cyan]Processing Sample {idx}:[/bold cyan] {query}")

        svg_name = f"sample_run_{idx}_{test_case['category'].lower().replace(' ', '_').replace('/', '_')}"
        state = run_single_query(workflow, query, export_svg_name=svg_name)
        chunks = state.get("retrieved_chunks", [])
        report = state.get("final_report", "")
        telemetry = state.get("telemetry", {})

        hit_rate = evaluate_retrieval_hit_rate(chunks, test_case["expected_section_id"])
        groundedness = evaluate_groundedness(report, chunks)

        results.append({
            "category": test_case["category"],
            "query": query,
            "retrieved_chunks": chunks,
            "final_report": report,
            "telemetry": telemetry,
            "hit_rate": hit_rate,
            "groundedness": groundedness
        })

    # Export sample_runs.md
    sample_runs_path = DOCS_DIR / "sample_runs.md"
    RAGEvaluator.generate_evaluation_report(results, sample_runs_path)
    console.print(f"[bold green]✓ Benchmark Trace Log exported to:[/bold green] [underline]{sample_runs_path}[/underline]")

    # Export LangGraph Architecture Diagram
    diagram_path = workflow.export_graph_diagram(DOCS_DIR)
    console.print(f"[bold green]✓ LangGraph Architecture Diagram exported to:[/bold green] [underline]{diagram_path}[/underline]\n")

    # Display Benchmark Results Table
    bench_table = Table(title="📊 Benchmark & Evaluation Results", border_style="gold1")
    bench_table.add_column("Category", style="cyan")
    bench_table.add_column("Query", style="italic")
    bench_table.add_column("Hit Rate @ K", justify="right")
    bench_table.add_column("Groundedness", justify="right")
    bench_table.add_column("BM25 Time", justify="right")
    bench_table.add_column("LLM Time", justify="right")
    bench_table.add_column("Status", justify="center")

    for r in results:
        status_str = "[bold green]PASS ✅[/bold green]" if r["hit_rate"] >= 0.5 and r["groundedness"] >= 0.5 else "[bold red]FAIL ❌[/bold red]"
        bench_table.add_row(
            r["category"],
            r["query"][:40] + "...",
            f"{r['hit_rate']:.2f}",
            f"{r['groundedness']:.2f}",
            f"{r['telemetry'].get('retrieval_latency_ms', 0.0):.2f} ms",
            f"{r['telemetry'].get('llm_latency_sec', 0.0):.2f} s",
            status_str
        )

    console.print(bench_table)


def main():
    parser = argparse.ArgumentParser(description="LangGraph Multi-Agent RAG System CLI")
    parser.add_argument("--query", "-q", type=str, help="Single query string to execute")
    parser.add_argument("--generate-artifacts", "-g", action="store_true", help="Run benchmark suite and generate docs/ artifacts")
    args = parser.parse_args()

    print_banner()

    api_key = get_gemini_api_key()
    if not api_key:
        console.print(
            "\n[bold red]⚠️  GEMINI_API_KEY is missing![/bold red]\n"
            "Please create a [bold white].env[/bold white] file in the root directory containing:\n"
            "[yellow]GEMINI_API_KEY=your_actual_gemini_api_key_here[/yellow]\n\n"
            "You can copy [bold white].env.example[/bold white] as a template.\n"
        )
        sys.exit(1)

    workflow = RAGWorkflow()

    if args.generate_artifacts:
        run_benchmark_and_artifacts(workflow)
        return

    if args.query:
        run_single_query(workflow, args.query)
        return

    # Interactive Loop if no arguments provided
    console.print("\n[bold green]Interactive Mode Active.[/bold green] Type your question below (or 'exit' / 'benchmark'):\n")

    while True:
        try:
            user_input = console.input("[bold cyan]Ask a question ❯ [/bold cyan]").strip()
            if not user_input:
                continue
            if user_input.lower() in ("exit", "quit", "q"):
                console.print("[dim]Exiting RAG system. Goodbye![/dim]")
                break
            if user_input.lower() in ("benchmark", "artifacts"):
                run_benchmark_and_artifacts(workflow)
                continue

            run_single_query(workflow, user_input)
        except (KeyboardInterrupt, EOFError):
            console.print("\n[dim]Session terminated.[/dim]")
            break


if __name__ == "__main__":
    main()
