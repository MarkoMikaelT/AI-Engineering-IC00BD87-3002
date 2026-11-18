# LiteratureExplorer evaluation plan

Use Ragas to measure whether LiteratureExplorer retrieves the right evidence and gives developers accurate, grounded answers about AI engineering.

1. **Build the benchmark (complete).** The [test sets](test_sets/) contain 100 short questions, 20 each for single-paper, paired paraphrase, cross-paper, broad, and unanswerable questions. Cases span a range of [literature CSV](AI%20Engineering%20Literature%20-%20Sheet1.csv) categories. The first three types include reference answers and paper locations. Broad questions include review criteria, and unanswerable questions specify the expected abstention.
2. **Capture the baseline.** Smoke-test the scoring pipeline with [sample.jsonl](test_sets/sample.jsonl) and local answers before calling the endpoint. Run the benchmark against the endpoint with Titan Text Embeddings v2 and Amazon Nova Lite v1:0. Record the question, answer, exact chunks passed to generation in retrieval order, source IDs or citations where available, latency, and errors. Record retrieval settings and pin the Ragas version and evaluator models. If the endpoint omits the ranked chunks, obtain them from retrieval traces before scoring retrieval or faithfulness.
3. **Score and review.** Apply the metrics below to questions with reference answers. Review broad answers for usefulness and grounding, and score Faithfulness and Response Relevancy when the required inputs are available. Report per-metric averages and scored counts overall and by question type. Compare each paraphrase with its paired direct question to check sensitivity to wording. Review a sample of scores, including low scores, against the papers. For unanswerable questions, report how often the system acknowledges missing evidence and how often it makes unsupported claims. When citations are returned, spot-check whether they support the associated claims.

| Ragas metric | What it measures |
| --- | --- |
| Context Precision | Whether chunks relevant to the reference answer rank near the top. |
| Context Recall | How much of the reference answer the retrieved chunks support. |
| Faithfulness | How many claims in the generated answer are supported by the retrieved chunks. |
| Response Relevancy | How directly the generated answer addresses the question. |
| Factual Correctness (F1) | How well the generated claims match and cover the reference claims. |

[Ragas metric documentation](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/)
