# Context precision evaluation

Requires Python 3.10 or newer. Run from the repository root:

```bash
python3 -m venv task2/.venv
source task2/.venv/bin/activate
pip install -r task2/requirements.txt
```

Edit the repository-root `.env` to replace the dummy API key and select an evaluator model.
The endpoint can be changed for an OpenAI-compatible provider that supports
structured outputs. Existing environment variables take precedence over `.env`.

```bash
python3 task2/evaluate_context_precision.py --dry-run
python3 task2/evaluate_context_precision.py
```

The first command validates the input without API calls or installed dependencies.
The second calls the evaluator LLM and saves scores to
`task2/context_precision_results.json`. API calls may incur charges.

The two exports represent the same question, not two independent answered
questions. The completion export contains the generated answer and contexts;
the context-only export contains the question and another context list. Both
lists are evaluated separately using the existing generated answer. Context
order and duplicate chunks are preserved; retrieval similarity scores are not
evaluation scores.

There is no human reference answer, so this example uses Ragas
`ContextUtilization`, the current collections API equivalent of
`LLMContextPrecisionWithoutReference`. It checks whether retrieved chunks help
support the generated answer and rewards relevant chunks ranked earlier.
Scores range from 0 to 1, with higher values indicating better ranking. This
does not establish that the generated answer is factually correct or penalize
all duplicate chunks. LLM judgments can vary between runs.

See the [Ragas context precision documentation](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/context_precision/).
