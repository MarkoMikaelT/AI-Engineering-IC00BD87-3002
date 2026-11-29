# Ragas evaluation

Requires Python 3.10 or newer. Run from the repository root:

```bash
python3 -m venv task2/.venv
source task2/.venv/bin/activate
pip install -r task2/requirements.txt
```

Edit the repository-root `.env` to replace the dummy API key and select an evaluator model.
The endpoint can be changed for an OpenAI-compatible provider that supports
structured outputs. Existing environment variables take precedence over `.env`.

## Run the JSONL test sets

Set `LITERATURE_EXPLORER_BASE_URL` to the OpenAI-compatible API base URL and
`LITERATURE_EXPLORER_API_KEY` to its key in the repository-root `.env`.
`LITERATURE_EXPLORER_MODEL` defaults to `literatureexplorer`. The endpoint must
return the generated answer and a top-level `contexts` array of objects with
`text` fields in retrieval order, as in the ReAct completion export. The Ragas
evaluator uses the existing `OPENAI_*` and `RAGAS_EVALUATOR_MODEL` settings.

```bash
python3 task2/capture_test_answers.py --dry-run
python3 task2/capture_test_answers.py --test-set sample
```

Capture defaults to all six sets, including the five-case smoke test. Pass
`--test-set single_paper paraphrase` to select specific sets. Capture writes
one matching JSONL file per set under `task2/test_answers/`, with each
question, generated answer, and ranked context strings. Rerunning capture
replaces the selected files after each set completes.

## Run all three Ragas metrics

```bash
python3 task2/evaluate_ragas.py --test-set sample
```

Pass the test set filename stem to `--test-set`. The evaluator matches cases by ID,
uses references from `test_sets/`, and reads ranked contexts and generated responses
from `test_answers/`. It writes per-case context precision, context recall, and
noise sensitivity scores to JSON and CSV reports in `task2/evaluation_results/ragas/`
using the selected test set name. Rerunning a set overwrites its reports.

Noise sensitivity uses Ragas's relevant-context mode. Cases with a missing reference
or empty context array are skipped. A missing generated response skips only noise
sensitivity. Skipped or undefined scores appear as null in JSON and blank in CSV.
Add `--dry-run` to validate inputs without API calls or report writes. Sets with
no scorable cases still produce reports without evaluator API calls.

## Notes

 - Gemma4 26B is used for evaluation model
