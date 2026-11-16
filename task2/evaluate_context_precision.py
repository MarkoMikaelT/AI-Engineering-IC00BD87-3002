"""Evaluate the supplied ReAct contexts against the supplied generated answer."""

import argparse
import asyncio
import json
import os
from pathlib import Path


HERE = Path(__file__).resolve().parent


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


async def evaluate(samples, output):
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
            score = await metric.ascore(
                user_input=sample["user_input"],
                response=sample["response"],
                retrieved_contexts=sample["retrieved_contexts"],
            )
            results.append({
                "file": sample["file"],
                "question": sample["user_input"],
                "context_count": len(sample["retrieved_contexts"]),
                "context_precision_without_reference": float(score.value),
            })
            print(f"{sample['file']}: {score.value:.4f}")

    report = {
        "metric": "ContextUtilization (context precision without reference)",
        "evaluator_model": model,
        "answer_source": "sample_WhatIsReAct.json",
        "results": results,
    }
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Saved results to {output}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="Validate inputs without dependencies or API calls.")
    parser.add_argument("--output", type=Path, default=HERE / "context_precision_results.json")
    args = parser.parse_args()
    samples = load_samples()
    if args.dry_run:
        for sample in samples:
            print(f"{sample['file']}: {sample['user_input']} ({len(sample['retrieved_contexts'])} contexts)")
        return
    asyncio.run(evaluate(samples, args.output))


if __name__ == "__main__":
    main()
