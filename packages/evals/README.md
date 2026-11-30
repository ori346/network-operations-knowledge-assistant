# noka-evals

Evaluation harness for the Network Operations Knowledge Assistant. Two eval
legs feed one composite promotion gate (≥ 0.70) for MLflow model-registry promotion:

1. **Telecom MCQ accuracy** — lm-eval custom tasks over the
   [GSMA/ot-lite](https://huggingface.co/datasets/GSMA/ot-lite) dataset
   (`teleqna` + `oranbench` configs, 50 questions each → ~100-question MCQ
   subset).
2. **RAG quality** — RAGAS (faithfulness, answer_relevancy,
   context_precision, context_recall) over 20 hand-written NOC questions in
   `ragas/noc_questions.jsonl` (17 grounded in the corpus runbooks, 3
   deliberately unanswerable to probe hallucination).

Composite = 0.5 × MCQ accuracy + 0.5 × RAGAS mean.

## Layout

- `tasks/` — lm-eval custom task YAMLs
- `ragas/noc_questions.jsonl` — RAGAS fixture questions
- `run_lm_eval.sh` — MCQ leg runner (needs a running OpenAI-compatible endpoint)
- `src/evals/pairs.py` — builds (question, answer, contexts, ground_truth)
  pairs from a running BFF
- `src/evals/ragas_runner.py` — RAGAS leg runner
- `src/evals/composite.py` + `gate.py` — composite score + promotion gate CLI

## Running

The heavy runners are an opt-in dependency group:

```bash
uv sync --group runners
```

MCQ leg (against e.g. the llama-server container):

```bash
./run_lm_eval.sh http://localhost:8080 gpt-oss-20b
```

RAGAS leg (against a running BFF + a judge LLM endpoint):

```bash
evals-ragas \
  --bff-url http://localhost:8000 \
  --model-api-url http://llama-server:8080/v1 \
  --model-name gpt-oss-20b \
  --output eval-results/ragas.json
```

`EVAL_MODEL_API_URL` / `EVAL_MODEL_NAME` (see root `.env.example`) are used
when the flags are omitted.

Promotion gate:

```bash
evals-gate \
  --lm-eval eval-results/lm-eval/results.json \
  --ragas eval-results/ragas.json \
  --output eval-results/gate-report.json
```

Exits 0 when the composite passes, 1 otherwise.

## Tests

```bash
uv run pytest
```

Covers the composite math, lm-eval/RAGAS result loading, fixture validation,
and BFF SSE pair-building — all without the heavy runner dependencies.
