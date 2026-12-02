"""Measure end-to-end RAG completion latency for the JSONL test sets."""

import argparse
import asyncio
import csv
import json
from pathlib import Path
from statistics import mean, median
from time import perf_counter

from capture_test_answers import TEST_SET_DIR, load_sut_settings, load_test_cases


HERE = Path(__file__).resolve().parent
RESULTS_DIR = HERE / "evaluation_results" / "latency"


async def evaluate(cases_by_set):
    from openai import APIError, AsyncOpenAI

    base_url, api_key, model = load_sut_settings()
    async with AsyncOpenAI(base_url=base_url, api_key=api_key, timeout=60.0, max_retries=0) as client:
        for name, cases in cases_by_set.items():
            results = []
            for case in cases:
                status = "ok"
                started = perf_counter()
                try:
                    completion = await client.chat.completions.create(
                        model=model,
                        messages=[{"role": "user", "content": case["user_input"]}],
                    )
                except APIError as exc:
                    elapsed_ms = (perf_counter() - started) * 1000
                    status = type(exc).__name__
                else:
                    elapsed_ms = (perf_counter() - started) * 1000
                    answer = completion.choices[0].message.content if completion.choices else None
                    if not isinstance(answer, str) or not answer.strip():
                        status = "empty_answer"
                results.append({
                    "file": case["file"],
                    "id": case["id"],
                    "question_type": case["question_type"],
                    "question": case["user_input"],
                    "latency_ms": round(elapsed_ms, 3),
                    "status": status,
                })
                print(f"{case['file']} / {case['id']}: {elapsed_ms:.1f} ms ({status})")
            write_reports(name, model, results)


def write_reports(name, model, results):
    latencies = [result["latency_ms"] for result in results if result["status"] == "ok"]
    report = {
        "metric": "end_to_end_latency_ms",
        "model": model,
        "summary": {
            "successful_requests": len(latencies),
            "failed_requests": len(results) - len(latencies),
            "mean_ms": round(mean(latencies), 3) if latencies else None,
            "median_ms": round(median(latencies), 3) if latencies else None,
        },
        "results": results,
    }
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    output = RESULTS_DIR / f"{name}.json"
    csv_output = output.with_suffix(".csv")
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    with csv_output.open("w", encoding="utf-8-sig", newline="") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=results[0].keys())
        writer.writeheader()
        writer.writerows(results)
    print(f"Saved results to {output}")
    print(f"Saved results to {csv_output}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    test_sets = {path.stem: path for path in sorted(TEST_SET_DIR.glob("*.jsonl"))}
    parser.add_argument("--test-set", nargs="+", choices=[*test_sets, "all"], default=["all"])
    parser.add_argument("--dry-run", action="store_true", help="Validate questions without API calls or report writes.")
    args = parser.parse_args()
    selected = test_sets if "all" in args.test_set else dict.fromkeys(args.test_set)
    if not selected:
        parser.error(f"no JSONL test sets found in {TEST_SET_DIR}")
    try:
        cases_by_set = {name: load_test_cases([test_sets[name]]) for name in selected}
        if args.dry_run:
            for name, cases in cases_by_set.items():
                print(f"{name}: {len(cases)} questions")
            return
        asyncio.run(evaluate(cases_by_set))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
