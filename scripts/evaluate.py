from __future__ import annotations

import argparse
import json
import math
import os
import statistics
import sys
import time
import uuid
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from sqlalchemy.orm import Session, sessionmaker

from documind.config import settings
from documind.database import Base, make_engine
from documind.models import Conversation
from documind.providers import LocalProviders
from documind.service import DocuMindService


def _matches_document(document: dict[str, Any], relevant: set[str]) -> bool:
    return document["id"] in relevant or document["filename"] in relevant


def evaluate(cases: list[dict[str, Any]], top_k: int) -> dict[str, Any]:
    try:
        import psutil
    except ImportError as exc:
        raise RuntimeError("Install backend requirements before running the evaluation.") from exc

    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
    settings.ensure_directories()
    engine = make_engine(settings.database_url)
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    service = DocuMindService(settings, LocalProviders(settings))
    process = psutil.Process()
    latencies: list[float] = []
    precisions: list[float] = []
    citation_results: list[bool] = []
    abstention_results: list[bool] = []
    cpu_percentages: list[float] = []
    case_results: list[dict[str, Any]] = []
    peak_rss = 0

    try:
        with factory() as db:
            for number, case in enumerate(cases, start=1):
                question = case["question"].strip()
                relevant = set(case.get("relevant_documents", []))
                should_abstain = bool(case.get("should_abstain", False))
                retrieved = service.retriever.search(db, question, top_k=top_k)
                if relevant:
                    hits = sum(_matches_document(
                        {"id": item.document.id, "filename": item.document.filename}, relevant,
                    ) for item in retrieved[:top_k])
                    precisions.append(hits / top_k)

                conversation = Conversation(
                    id=str(uuid.uuid4()), title=f"Evaluation case {number}",
                )
                db.add(conversation)
                db.commit()
                cpu_before = process.cpu_times().user + process.cpu_times().system
                started = time.perf_counter()
                try:
                    response = service.answer(
                        db, question, conversation_id=conversation.id, top_k=top_k,
                        document_ids=case.get("document_ids"),
                    )
                finally:
                    elapsed_ms = (time.perf_counter() - started) * 1000
                    latencies.append(elapsed_ms)
                    cpu_after_times = process.cpu_times()
                    cpu_after = cpu_after_times.user + cpu_after_times.system
                    cpu_percentages.append(
                        100 * (cpu_after - cpu_before) / max(elapsed_ms / 1000, 1e-9) / max(os.cpu_count() or 1, 1)
                    )
                    db.delete(conversation)
                    db.commit()

                citations = response["citations"]
                expected_citations = case.get("expected_citations")
                if expected_citations is not None:
                    expected = {
                        (item.get("document"), item.get("page"))
                        for item in expected_citations
                    }
                    citation_ok = bool(citations) and all(
                        any(
                            (item.get("filename") == document or item.get("document_id") == document)
                            and (page is None or item.get("page") == page)
                            for document, page in expected
                        )
                        for item in citations
                    )
                    citation_results.append(citation_ok)
                elif relevant:
                    citation_results.append(bool(citations) and all(
                        item.get("filename") in relevant or item.get("document_id") in relevant
                        for item in citations
                    ))

                abstained = bool(response["abstained"])
                abstention_results.append(abstained == should_abstain)
                peak_rss = max(peak_rss, process.memory_info().rss)
                case_results.append({
                    "case": number,
                    "retrieved_count": len(retrieved),
                    "abstained": abstained,
                    "abstention_correct": abstained == should_abstain,
                    "citation_count": len(citations),
                    "answer_latency_ms": round(elapsed_ms, 2),
                })
    finally:
        engine.dispose()

    return {
        "cases": len(cases),
        "retrieval_precision_at_k": round(statistics.mean(precisions), 4) if precisions else None,
        "retrieval_precision_cases": len(precisions),
        "citation_accuracy": round(sum(citation_results) / len(citation_results), 4) if citation_results else None,
        "citation_evaluated_cases": len(citation_results),
        "abstention_accuracy": round(sum(abstention_results) / len(abstention_results), 4) if abstention_results else None,
        "abstention_evaluated_cases": len(abstention_results),
        "answer_latency_ms": {
            "mean": round(statistics.mean(latencies), 2) if latencies else None,
            "p95": round(sorted(latencies)[max(0, math.ceil(len(latencies) * 0.95) - 1)], 2) if latencies else None,
        },
        "resource_usage": {
            "cpu_count": os.cpu_count(),
            "mean_process_cpu_percent": round(statistics.mean(cpu_percentages), 2) if cpu_percentages else None,
            "process_memory_percent": process.memory_percent(),
            "peak_process_rss_bytes": peak_rss,
            "disk_percent": psutil.disk_usage(str(settings.data_dir)).percent,
            "disk_free_bytes": psutil.disk_usage(str(settings.data_dir)).free,
        },
        "results": case_results,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate local retrieval, citations, abstention, latency, and resource use.")
    parser.add_argument("--cases", required=True, type=Path, help="JSON array with question and expected document/citation fields.")
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--output", type=Path, help="Optional path for the JSON report.")
    args = parser.parse_args()
    if not 1 <= args.top_k <= 20:
        parser.error("--top-k must be between 1 and 20.")
    cases = json.loads(args.cases.read_text(encoding="utf-8"))
    if not isinstance(cases, list) or not cases:
        parser.error("--cases must contain a non-empty JSON array.")
    for index, case in enumerate(cases, start=1):
        if not isinstance(case, dict) or not isinstance(case.get("question"), str) or not case["question"].strip():
            parser.error(f"Case {index} must be an object with a non-empty question.")
        if "relevant_documents" in case and not isinstance(case["relevant_documents"], list):
            parser.error(f"Case {index} relevant_documents must be an array.")

    report = json.dumps(evaluate(cases, args.top_k), indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(report + "\n", encoding="utf-8")
    else:
        print(report)


if __name__ == "__main__":
    main()
