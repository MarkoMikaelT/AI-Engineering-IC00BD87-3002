"""Evaluate context precision, context recall, and faithfulness from saved answers."""

import argparse
import asyncio
import csv
import json
import math
import os
from pathlib import Path
from time import monotonic

from capture_test_answers import TEST_ANSWER_DIR, TEST_SET_DIR, load_test_cases


HERE = Path(__file__).resolve().parent
RESULTS_DIR = HERE / "evaluation_results" / "ragas"
METRIC_FIELDS = ("context_precision", "context_recall", "faithfulness")


def load_saved_samples(test_path):
    samples = []
    cases = load_test_cases([test_path])
    answer_path = TEST_ANSWER_DIR / test_path.name
    answers = {answer["id"]: answer for answer in load_test_cases([answer_path])}
    expected_ids = {case["id"] for case in cases}
    missing = expected_ids - answers.keys()
    extra = answers.keys() - expected_ids
    if missing or extra:
        raise ValueError(
            f"{answer_path}: missing IDs {sorted(missing)}, unexpected IDs {sorted(extra)}."
        )
    for case in cases:
        answer = answers[case["id"]]
        label = f"{answer_path} / {case['id']}"
        if any(answer[field] != case[field] for field in ("user_input", "question_type")):
            raise ValueError(f"{label}: saved question or question type differs from the test set.")
        reference = case.get("reference")
        contexts = answer.get("retrieved_contexts")
        if reference is not None and not isinstance(reference, str):
            raise ValueError(f"{test_path} / {case['id']}: expected a string or null reference.")
        if not isinstance(contexts, list) or any(
            not isinstance(context, str) or not context.strip() for context in contexts
        ):
            raise ValueError(f"{label}: expected an array of nonempty context strings.")
        samples.append({**case, "retrieved_contexts": contexts, "response": answer.get("response")})
    return samples


def sample_label(sample):
    return f"{sample['file']} / {sample['id']}"


def metric_skip_reasons(sample):
    if not sample["retrieved_contexts"]:
        return dict.fromkeys(METRIC_FIELDS, "no retrieved contexts")
    reasons = {}
    if not (sample.get("reference") or "").strip():
        reasons.update(context_precision="missing reference", context_recall="missing reference")
    response = sample["response"]
    if not isinstance(response, str) or not response.strip():
        reasons["faithfulness"] = "missing response"
    return reasons


def write_reports(report, output):
    csv_output = output.with_suffix(".csv")
    fields = (
        "file", "id", "question_type", "question", "context_count",
        *METRIC_FIELDS, "status", "skip_reason",
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    with csv_output.open("w", encoding="utf-8-sig", newline="") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(report["results"])
    print(f"Saved results to {output}")
    print(f"Saved results to {csv_output}")


def make_result(sample):
    reasons = metric_skip_reasons(sample)
    return {
        "file": sample["file"],
        "id": sample["id"],
        "question_type": sample["question_type"],
        "question": sample["user_input"],
        "context_count": len(sample["retrieved_contexts"]),
        **dict.fromkeys(METRIC_FIELDS),
        "status": "skipped" if len(reasons) == len(METRIC_FIELDS) else "pending",
        "skip_reason": ", ".join(f"{name}: {reason}" for name, reason in reasons.items()),
    }


async def score_samples(samples, results):
    from dotenv import load_dotenv
    from openai import AsyncOpenAI
    from ragas.llms import llm_factory
    from ragas.metrics.collections import ContextPrecision, ContextRecall, Faithfulness

    load_dotenv(HERE.parent / ".env")
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    model = os.getenv("RAGAS_EVALUATOR_MODEL", "").strip()
    if not api_key or not model:
        raise ValueError("Set OPENAI_API_KEY and RAGAS_EVALUATOR_MODEL in the repository-root .env.")

    print(f"Evaluator model: {model}", flush=True)
    async with AsyncOpenAI(
        api_key=api_key,
        base_url=os.getenv("OPENAI_BASE_URL") or None,
        timeout=60.0,
        max_retries=2,
    ) as client:
        llm = llm_factory(model, client=client, max_tokens=4096)
        metrics = {
            "context_precision": ContextPrecision(llm=llm),
            "context_recall": ContextRecall(llm=llm),
            "faithfulness": Faithfulness(llm=llm),
        }
        for index, (sample, result) in enumerate(zip(samples, results), start=1):
            progress = f"[{index}/{len(samples)}] {sample_label(sample)}"
            if result["status"] == "skipped":
                print(f"{progress}: skipped ({result['skip_reason']})", flush=True)
                continue

            print(f"{progress}: scoring {result['context_count']} retrieved contexts", flush=True)
            inputs = {field: sample[field] for field in ("user_input", "retrieved_contexts")}
            skipped = metric_skip_reasons(sample)
            reasons = [result["skip_reason"]] if skipped else []
            for name, metric in metrics.items():
                if name in skipped:
                    print(f"  {name}: skipped ({skipped[name]})", flush=True)
                    continue
                answer_field = "response" if name == "faithfulness" else "reference"
                metric_inputs = {**inputs, answer_field: sample[answer_field]}
                print(f"  {name}: running", flush=True)
                started = monotonic()
                try:
                    score = float((await metric.ascore(**metric_inputs)).value)
                except Exception as exc:
                    raise RuntimeError(
                        f"{progress}: {name} failed after {monotonic() - started:.1f}s "
                        f"({type(exc).__name__}): {exc}"
                    ) from exc
                if math.isfinite(score):
                    result[name] = score
                    details = f"{score:.4f}"
                else:
                    reasons.append(f"{name}: undefined score")
                    details = "undefined score"
                print(f"  {name}: {details} ({monotonic() - started:.1f}s)", flush=True)

            result.update(status="partial" if reasons else "scored", skip_reason=", ".join(reasons))
    return model


async def evaluate(name, samples, results):
    model = None
    if any(result["status"] == "pending" for result in results):
        model = await score_samples(samples, results)
    else:
        print("No scorable cases. Writing reports with skipped cases only.", flush=True)
    write_reports(
        {
            "metrics": list(METRIC_FIELDS),
            "evaluator_model": model,
            "reference_source": f"test_sets/{name}.jsonl",
            "answer_source": f"test_answers/{name}.jsonl",
            "results": results,
        },
        RESULTS_DIR / f"{name}.json",
    )
    counts = {status: sum(result["status"] == status for result in results)
              for status in ("scored", "partial", "skipped")}
    print("Finished: " + ", ".join(f"{count} {status}" for status, count in counts.items()), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    test_sets = {path.stem: path for path in sorted(TEST_SET_DIR.glob("*.jsonl"))}
    parser.add_argument("--test-set", required=True, choices=test_sets, help="Name of the test set to evaluate.")
    parser.add_argument("--dry-run", action="store_true", help="Validate inputs without API calls or reports.")
    args = parser.parse_args()
    try:
        samples = load_saved_samples(test_sets[args.test_set])
        results = [make_result(sample) for sample in samples]
        scorable = sum(result["status"] == "pending" for result in results)
        print(
            f"Loaded {len(samples)} cases for {args.test_set}: "
            f"{scorable} scorable, {len(samples) - scorable} skipped.",
            flush=True,
        )
        if args.dry_run or not scorable:
            for sample, result in zip(samples, results):
                details = result["skip_reason"] or f"{result['context_count']} contexts"
                print(f"{sample_label(sample)}: {details}", flush=True)
        if not args.dry_run:
            asyncio.run(evaluate(args.test_set, samples, results))
    except (OSError, ValueError, RuntimeError) as exc:
        parser.exit(1, f"Evaluation failed: {exc}\n")


if __name__ == "__main__":
    main()
