# Ragas evaluation

Requires Python 3.10 or newer. Run from the repository root:

```bash
python3 -m venv task2/.venv
source task2/.venv/bin/activate
pip install -r task2/requirements.txt
```

## Run the evaluations

In the repository-root `.env`, set `SUT_BASE_URL`, `SUT_API_KEY`, and
`SUT_MODEL` for answer capture and latency. Set `OPENAI_API_KEY` and
`RAGAS_EVALUATOR_MODEL` for scoring. Set `OPENAI_BASE_URL` if using a custom
evaluator endpoint. Existing environment variables take precedence.

Run from the repository root:

```bash
# Capture answers and ranked contexts for the scoring scripts
python3 task2/capture_test_answers.py --test-set sample

# Ragas context precision, context recall, and faithfulness
python3 task2/evaluate_ragas.py --test-set sample

# Standalone context precision NOT USED IN REPORT
python3 task2/evaluate_context_precision.py --test-set sample

# Live RAG endpoint latency
python3 task2/evaluate_latency.py --test-set sample
```

Replace `sample` with a filename stem from `task2/test_sets/`.
Add `--dry-run` to validate inputs without API calls. Evaluations write JSON
and CSV reports to their respective folders under `task2/evaluation_results/`.

## Notes

 - Gemma4 26B is used for evaluation model
