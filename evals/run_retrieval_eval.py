"""Score retrieval against a labelled suite. Exit 1 if a gate fails.

    uv run python evals/run_retrieval_eval.py --suite retrieval_v1
    uv run python evals/run_retrieval_eval.py --suite retrieval_v1 --mode vector
    uv run python evals/run_retrieval_eval.py --suite retrieval_v1 --publish
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from pathlib import Path

import yaml

from opsagent.config import ROOT, settings
from opsagent.knowledge.retrieve import Citation, retrieve

DATASETS = ROOT / "evals" / "datasets"
RESULTS = ROOT / "evals" / "results"
SCORECARD = ROOT / "docs" / "scorecard.md"
THRESHOLDS = ROOT / "evals" / "thresholds.yaml"

ANSWERABLE_KINDS = {"exact-token", "paraphrase", "multi-hop"}


def load_suite(name: str) -> list[dict]:
    path = DATASETS / f"{name}.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def rank_articles(hits: list[Citation]) -> list[str]:
    """Distinct article ids in retrieval order. A long article contributes once."""
    seen: set[str] = set()
    ranked: list[str] = []
    for hit in hits:
        if hit.article_id not in seen:
            seen.add(hit.article_id)
            ranked.append(hit.article_id)
    return ranked


def recall_at_k(hits: list[Citation], expected: list[str], k: int = 3) -> float:
    if not expected:
        return 1.0
    found = set(rank_articles(hits)[:k]) & set(expected)
    return len(found) / len(expected)


def reciprocal_rank(hits: list[Citation], expected: list[str]) -> float:
    if not expected:
        return 0.0
    for position, article_id in enumerate(rank_articles(hits), start=1):
        if article_id in expected:
            return 1.0 / position
    return 0.0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", default="retrieval_v1")
    parser.add_argument("--mode", choices=["text", "vector", "hybrid"], default="hybrid")
    parser.add_argument("--no-semantic", action="store_true")
    parser.add_argument("--k", type=int, default=8, help="chunks requested per query")
    parser.add_argument("--floor", type=float, default=1.5, help="reranker score that counts as confident")
    parser.add_argument("--publish", action="store_true", help="write the block into docs/scorecard.md")
    args = parser.parse_args()

    suite = load_suite(args.suite)
    semantic = not args.no_semantic
    cases: list[dict] = []

    for case in suite:
        started = time.perf_counter()
        response = retrieve(case["query"], args.k, mode=args.mode, semantic=semantic)
        latency_ms = int((time.perf_counter() - started) * 1000)
        top_score = next((h.reranker_score for h in response.results if h.reranker_score is not None), None)
        cases.append({
            **case,
            "recall@3": round(recall_at_k(response.results, case["expected_article_ids"]), 4),
            "rr": round(reciprocal_rank(response.results, case["expected_article_ids"]), 4),
            "top_articles": rank_articles(response.results)[:5],
            "top_reranker_score": round(top_score, 4) if top_score is not None else None,
            "latency_ms": latency_ms,
        })

    answerable = [c for c in cases if c["kind"] in ANSWERABLE_KINDS]
    unanswerable = [c for c in cases if c["kind"] not in ANSWERABLE_KINDS]
    recall = statistics.fmean(c["recall@3"] for c in answerable)
    mrr = statistics.fmean(c["rr"] for c in answerable)
    leaks = [
        c for c in unanswerable
        if c["top_reranker_score"] is not None and c["top_reranker_score"] >= args.floor
    ]
    latencies = sorted(c["latency_ms"] for c in cases)
    p95 = latencies[min(len(latencies) - 1, int(0.95 * len(latencies)))]

    label = f"{args.mode}{'+semantic' if semantic else ''}"
    print(f"\n{args.suite} · mode={label} · {len(cases)} cases · k={args.k}\n")
    print(f"{'id':4} {'kind':12} {'r@3':>5} {'rr':>5}  top-1 article")
    print("-" * 78)
    for case in cases:
        top1 = case["top_articles"][0] if case["top_articles"] else "-"
        print(f"{case['id']:4} {case['kind']:12} {case['recall@3']:5.2f} {case['rr']:5.2f}  {top1}")
    print("-" * 78)
    print(f"recall@3 {recall:.3f}   mrr {mrr:.3f}   p95 {p95} ms   "
          f"unanswerable leaks {len(leaks)}/{len(unanswerable)}")

    worst = sorted((c for c in answerable if c["recall@3"] < 1.0), key=lambda c: (c["recall@3"], c["rr"]))
    if worst:
        case = worst[0]
        print(f"\nworst case: {case['id']} — {case['query']}")
        print(f"  expected {case['expected_article_ids']}")
        print(f"  got      {case['top_articles']}")

    payload = {
        "suite": args.suite, "mode": label, "k": args.k, "floor": args.floor,
        "ran_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "index": settings.index_name, "embed_deployment": settings.embed_deployment,
        "dimensions": settings.embed_dimensions,
        "summary": {"recall@3": round(recall, 4), "mrr": round(mrr, 4),
                    "p50_ms": latencies[len(latencies) // 2], "p95_ms": p95,
                    "unanswerable_leaks": len(leaks), "unanswerable_total": len(unanswerable),
                    "cases": len(cases)},
        "cases": cases,
    }
    RESULTS.mkdir(parents=True, exist_ok=True)
    results_path = RESULTS / f"{args.suite}_{args.mode}{'_nosem' if not semantic else ''}.json"
    results_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"\nwritten: {results_path.relative_to(ROOT)}")

    if args.publish:
        publish_block(payload)

    config = yaml.safe_load(THRESHOLDS.read_text(encoding="utf-8"))
    gate = config["retrieval"]
    goal = config.get("targets", {}).get("retrieval", {})
    pinned = config.get("pinned", "n/a")
    failures = []
    if recall < gate["recall_at_3"]:
        failures.append(f"recall@3 {recall:.3f} < {gate['recall_at_3']}")
    if mrr < gate["mrr"]:
        failures.append(f"mrr {mrr:.3f} < {gate['mrr']}")
    if len(leaks) > gate["unanswerable_leaks_max"]:
        failures.append(f"unanswerable leaks {len(leaks)} > {gate['unanswerable_leaks_max']}")

    # The gate is a regression detector pinned to the measured baseline; it sets the
    # exit code. The target is the quality goal and is printed, never enforced.
    if failures:
        print(f"\ngate (regression, pinned {pinned}): GATE FAILED")
        for failure in failures:
            print(f"  - {failure}")
    else:
        print(f"\ngate (regression, pinned {pinned}): passed")

    if goal:
        print("\ntarget (quality goal, not enforced by the gate):")
        if "recall_at_3" in goal:
            verdict = "met" if recall >= goal["recall_at_3"] else "not met"
            print(f"  recall@3 {recall:.3f} vs {goal['recall_at_3']:.2f} — {verdict}")
        if "unanswerable_leaks_max" in goal:
            verdict = "met" if len(leaks) <= goal["unanswerable_leaks_max"] else "not met"
            print(f"  unanswerable leaks {len(leaks)} vs <= {goal['unanswerable_leaks_max']} — {verdict}")

    return 1 if failures else 0


def publish_block(payload: dict) -> None:
    """Replace the retrieval block in the scorecard, or add it if missing."""
    summary = payload["summary"]
    config = yaml.safe_load(THRESHOLDS.read_text(encoding="utf-8"))
    gate = config["retrieval"]
    goal = config.get("targets", {}).get("retrieval", {})
    pinned = config.get("pinned", "n/a")
    target_parts = []
    if "recall_at_3" in goal:
        verdict = "met" if summary["recall@3"] >= goal["recall_at_3"] else "not met"
        target_parts.append(f"recall@3 ≥ {goal['recall_at_3']:.2f} ({verdict})")
    if "unanswerable_leaks_max" in goal:
        verdict = "met" if summary["unanswerable_leaks"] <= goal["unanswerable_leaks_max"] else "not met"
        target_parts.append(f"leaks ≤ {goal['unanswerable_leaks_max']} ({verdict})")
    block = "\n".join([
        "<!-- BEGIN:retrieval -->",
        f"_Generated by `evals/run_retrieval_eval.py --suite {payload['suite']} "
        f"--mode {payload['mode']}` on {payload['ran_at']}._",
        "",
        "| Metric | Gate | Current |",
        "|---|---|---|",
        f"| Retrieval recall@3 (13 cases) | ≥ {gate['recall_at_3']:.2f} | **{summary['recall@3']:.3f}** |",
        f"| MRR (13 cases) | ≥ {gate['mrr']:.2f} | {summary['mrr']:.3f} |",
        f"| Unanswerable leaks above floor | ≤ {gate['unanswerable_leaks_max']} | {summary['unanswerable_leaks']} / {summary['unanswerable_total']} |",
        f"| p50 / p95 retrieval latency | — | {summary['p50_ms']} / {summary['p95_ms']} ms |",
        f"| Index | — | `{payload['index']}`, {payload['dimensions']} dims |",
        f"| Embedding model | — | `{payload['embed_deployment']}` |",
        "",
        f"_Gate: regression line pinned to the {pinned} baseline. Target: "
        + ", ".join(target_parts) + "._",
        "<!-- END:retrieval -->",
    ])
    text = SCORECARD.read_text(encoding="utf-8")
    if "<!-- BEGIN:retrieval -->" in text:
        head, _, rest = text.partition("<!-- BEGIN:retrieval -->")
        _, _, tail = rest.partition("<!-- END:retrieval -->")
        text = head + block + tail
    else:
        text = text.rstrip() + "\n\n## Retrieval (W2)\n\n" + block + "\n"
    SCORECARD.write_text(text, encoding="utf-8")
    print(f"updated: docs/scorecard.md")


if __name__ == "__main__":
    sys.exit(main())