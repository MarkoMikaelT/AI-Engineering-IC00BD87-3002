"""Capture LiteratureExplorer answers and ranked contexts for the JSONL test sets."""

import argparse
import asyncio
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

HERE = Path(__file__).resolve().parent
TEST_SET_DIR = HERE / "test_sets"
TEST_ANSWER_DIR = HERE / "test_answers"


def load_test_cases(paths):
    cases = []
    for path in paths:
        seen_ids = set()
        with path.open(encoding="utf-8") as source:
            for line_number, line in enumerate(source, 1):
                if not line.strip():
                    continue
                location = f"{path.name}:{line_number}"
                try:
                    row = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise ValueError(f"{location}: {exc.msg}") from exc
                fields = ("id", "question_type", "user_input")
                if not isinstance(row, dict) or any(
                    not isinstance(row.get(field), str) or not row[field].strip()
                    for field in fields
                ):
                    raise ValueError(f"{location}: expected nonempty id, question_type, and user_input.")
                if row["id"] in seen_ids:
                    raise ValueError(f"{location}: duplicate case ID {row['id']}.")
                seen_ids.add(row["id"])
                cases.append({**row, "file": path.name})
        if not seen_ids:
            raise ValueError(f"{path.name}: expected at least one test case.")
    return cases


async def collect_test_samples(cases, base_url, api_key, model):
    from openai import AsyncOpenAI

    samples = []
    async with AsyncOpenAI(base_url=base_url, api_key=api_key, timeout=60.0, max_retries=2) as client:
        for case in cases:
            completion = await client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": case["user_input"]}],
            )
            data = completion.model_dump()
            response = completion.choices[0].message.content if completion.choices else None
            chunks = data.get("contexts")
            label = f"{case['file']} / {case['id']}"
            if not isinstance(response, str) or not response.strip():
                raise ValueError(f"{label}: LiteratureExplorer returned no answer.")
            if not isinstance(chunks, list) or any(
                not isinstance(chunk, dict)
                or not isinstance(chunk.get("text"), str)
                or not chunk["text"].strip()
                for chunk in chunks
            ):
                raise ValueError(f"{label}: expected LiteratureExplorer to return a ranked contexts array with text.")
            samples.append({
                **case,
                "response": response,
                "retrieved_contexts": [chunk["text"] for chunk in chunks],
            })
    return samples


def load_sut_settings():
    from dotenv import load_dotenv

    load_dotenv(HERE.parent / ".env")
    base_url = os.getenv("SUT_BASE_URL", "").strip()
    api_key = os.getenv("SUT_API_KEY", "").strip()
    model = os.getenv("SUT_MODEL", "").strip()
    if not base_url or not api_key or not model:
        raise ValueError("Set SUT_BASE_URL, SUT_API_KEY, and SUT_MODEL.")
    return base_url, api_key, model


async def capture(cases_by_set):
    base_url, api_key, model = load_sut_settings()
    TEST_ANSWER_DIR.mkdir(exist_ok=True)
    for name, cases in cases_by_set.items():
        samples = await collect_test_samples(cases, base_url, api_key, model)
        output = TEST_ANSWER_DIR / f"{name}.jsonl"
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=TEST_ANSWER_DIR, delete=False) as temp:
            temporary_path = Path(temp.name)
            try:
                for sample in samples:
                    temp.write(json.dumps(sample, ensure_ascii=False) + "\n")
                temp.close()
                temporary_path.replace(output)
            finally:
                temporary_path.unlink(missing_ok=True)
        print(f"Saved {len(samples)} answers to {output}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    test_sets = {path.stem: path for path in sorted(TEST_SET_DIR.glob("*.jsonl"))}
    parser.add_argument("--test-set", nargs="+", choices=[*test_sets, "all"], default=["all"])
    parser.add_argument("--dry-run", action="store_true", help="Validate questions without contacting the SUT.")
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
        asyncio.run(capture(cases_by_set))
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
