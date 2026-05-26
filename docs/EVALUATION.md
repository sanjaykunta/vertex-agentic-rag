# Evaluation

The first evaluation loop is deliberately simple and inspectable. Golden cases in `eval_data/golden.json` define a question and the key terms a grounded answer should contain.

Run locally:

```bash
curl -X POST http://localhost:8080/evaluate
```

Run against Cloud Run:

```bash
curl -X POST "${SERVICE_URL}/evaluate"
```

The response includes:

- score per case
- matched expected terms
- generated answer
- average score

Evaluation outputs are written to Cloud Storage when `STORAGE_BUCKET` is configured, or to `.artifacts/evaluations` during local development.
