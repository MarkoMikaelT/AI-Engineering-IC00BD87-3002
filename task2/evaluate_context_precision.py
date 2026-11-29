"""Evaluate context precision using the ReAct exports or saved JSONL test answers."""

import argparse
import asyncio
import csv
import json
import os
from pathlib import Path

from capture_test_answers import TEST_ANSWER_DIR, TEST_SET_DIR, load_test_cases


HERE = Path(__file__).resolve().parent
RESULTS_DIR = HERE / "evaluation_results" / "context_precision"


def load_samples():
    """The context-only export shares the answer in the completion export."""
    completion_path = HERE / "sample_WhatIsReAct.json"
    context_path = HERE / "sample_WhatIsReAct_context.json"
    completion = json.loads(completion_path.read_text(encoding="utf-8"))
    context_export = json.loads(context_path.read_text(encoding="utf-8"))
    question = context_export["query"]
    response = completion["choices"][0]["message"]["content"]
    if not isinstance(question, str) or not question.strip():
        raise ValueError("The query must be a nonempty string.")
    if not isinstance(response, str) or not response.strip():
        raise ValueError("The generated answer must be a nonempty string.")

    samples = []
    for path, data in [(completion_path, completion), (context_path, context_export)]:
        # Keep retrieval order and duplicates: both influence ranked precision.
        contexts = [chunk["text"] for chunk in data["contexts"]]
        if not contexts or any(not isinstance(c, str) or not c.strip() for c in contexts):
            raise ValueError(f"{path.name}: expected nonempty context strings.")
        samples.append({
            "file": path.name,
            "user_input": question,
            "response": response,
            "retrieved_contexts": contexts,
        })
    return samples


def load_saved_samples(test_paths):
    samples = []
    for test_path in test_paths:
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
            response = answer.get("response")
            contexts = answer.get("retrieved_contexts")
            if not isinstance(response, str) or not response.strip():
                raise ValueError(f"{label}: expected a nonempty response.")
            if not isinstance(contexts, list) or any(
                not isinstance(context, str) or not context.strip() for context in contexts
            ):
                raise ValueError(f"{label}: expected an array of nonempty context strings.")
            samples.append({**case, "response": response, "retrieved_contexts": contexts})
    return samples


def sample_label(sample):
    return f"{sample['file']} / {sample['id']}" if "id" in sample else sample["file"]


async def evaluate(samples, output, answer_source="sample_WhatIsReAct.json"):
    from dotenv import load_dotenv
    from openai import AsyncOpenAI
    from ragas.llms import llm_factory
    from ragas.metrics.collections import ContextUtilization

    load_dotenv(HERE.parent / ".env")
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise ValueError("Set OPENAI_API_KEY in the repository-root .env before evaluating.")
    model = os.getenv("RAGAS_EVALUATOR_MODEL")
    async with AsyncOpenAI(
        api_key=api_key,
        base_url=os.getenv("OPENAI_BASE_URL") or None,
        timeout=60.0,
        max_retries=2,
    ) as client:
        llm = llm_factory(model, client=client)
        # Current name for context precision without a reference answer.
        metric = ContextUtilization(llm=llm)
        results = []
        for sample in samples:
            contexts = sample["retrieved_contexts"]
            result = {
                "file": sample["file"],
                "question": sample["user_input"],
                "context_count": len(contexts),
            }
            if "id" in sample:
                result.update(id=sample["id"], question_type=sample["question_type"])
            if contexts:
                score = await metric.ascore(
                    user_input=sample["user_input"],
                    response=sample["response"],
                    retrieved_contexts=contexts,
                )
                result["context_precision_without_reference"] = float(score.value)
                print(f"{sample_label(sample)}: {score.value}")
            else:
                result.update(context_precision_without_reference=None, status="skipped")
                print(f"{sample_label(sample)}: skipped (no retrieved contexts)")
            results.append(result)

    report = {
        "metric": "ContextUtilization (context precision without reference)",
        "evaluator_model": model,
        "answer_source": answer_source,
        "results": results,
    }
    write_reports(report, output)


def write_reports(report, output):
    csv_output = output.with_suffix(".csv")
    fields = (
        "file", "id", "question_type", "question", "context_count",
        "context_precision_without_reference", "status",
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    with csv_output.open("w", encoding="utf-8-sig", newline="") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(report["results"])
    print(f"Saved results to {output}")
    print(f"Saved results to {csv_output}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    test_sets = {path.stem: path for path in sorted(TEST_SET_DIR.glob("*.jsonl"))}
    parser.add_argument(
        "--test-set", nargs="+", choices=test_sets,
        help="Evaluate saved answers for the selected test sets.",
    )
    parser.add_argument("--dry-run", action="store_true", help="Validate inputs without dependencies or API calls.")
    args = parser.parse_args()
    try:
        if args.test_set:
            samples_by_set = {
                name: load_saved_samples([test_sets[name]])
                for name in dict.fromkeys(args.test_set)
            }
            runs = [
                (samples, RESULTS_DIR / f"{name}.json", f"test_answers/{name}.jsonl")
                for name, samples in samples_by_set.items()
            ]
        else:
            runs = [(
                load_samples(),
                RESULTS_DIR / "react_exports.json",
                "sample_WhatIsReAct.json",
            )]
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    for samples, output, answer_source in runs:
        if args.dry_run:
            for sample in samples:
                print(f"{sample_label(sample)}: {sample['user_input']} ({len(sample['retrieved_contexts'])} contexts)")
        else:
            asyncio.run(evaluate(samples, output, answer_source))


if __name__ == "__main__":
    main()
