# Ragas evaluation

Requires Python 3.10 or newer. Run from the repository root:

Linux
```bash
python3 -m venv task2/.venv
source task2/.venv/bin/activate
pip install -r task2/requirements.txt
```

Windows
```bash
python -m venv task2/.venv
source task2/.venv/Scripts/activate
python -m pip install -r task2/requirements.txt
```

## Example .env

At project root .env file content:

```txt
OPENAI_API_KEY=<EVALUATOR API KEY>
RAGAS_EVALUATOR_MODEL=<EVALUATOR MODEL ID>
OPENAI_BASE_URL=<EVALUATOR URL>

SUT_BASE_URL=<SUT URL>
SUT_API_KEY=<SUT API KEY>
SUT_MODEL=<SUT MODEL ID>
```

## Run the evaluations

Set previous .env file before following steps.

NOTE depending on your setup use *python* or *python3*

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
