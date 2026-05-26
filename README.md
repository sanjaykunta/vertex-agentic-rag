# Vertex Agentic RAG on Google Cloud

A production-shaped retrieval augmented generation service using FastAPI, Vertex AI Gemini, Cloud Run, Cloud Storage, Cloud Logging, and a lightweight answer quality evaluation loop.

## Capabilities

- **Vertex AI Gemini integration:** generation goes through the Google Gen AI SDK in Vertex AI mode, not a direct consumer Gemini key.
- **Agentic orchestration:** the service loads documents, retrieves relevant chunks, calls Gemini with grounded context, returns citations, and emits a tool trace.
- **LangGraph agent router:** `/agent` uses a compiled LangGraph workflow to classify requests and route them to grounded Q&A, corpus summary, citation explanation, source listing, or evaluation nodes.
- **Cloud-native deployment:** the app is container-ready and deployable to Cloud Run with one script.
- **Artifact storage:** source documents and evaluation outputs persist in Cloud Storage when `STORAGE_BUCKET` is configured.
- **Observability:** structured logs are emitted to stdout locally and can be routed through Cloud Logging in Google Cloud.
- **Evaluation:** `/evaluate` runs golden cases and scores whether grounded answers include expected factual terms.

## Architecture

```mermaid
flowchart LR
    User["User or Client"] --> API["FastAPI on Cloud Run"]
    API --> Graph["LangGraph StateGraph"]
    Graph --> Agent["RAG Agent"]
    Agent --> Store["Cloud Storage artifacts"]
    Agent --> Retriever["Keyword chunk retriever"]
    Agent --> Vertex["Vertex AI Gemini"]
    API --> Logging["Cloud Logging"]
    Agent --> Eval["Evaluation results"]
    Eval --> Store
```

More detail lives in [docs/ARCHITECTURE.md](/Users/sanjaykunta/Documents/Codex/2026-05-26/vertex-agentic-rag/docs/ARCHITECTURE.md).

## Local Run

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8080
```

Seed a sample document:

```bash
curl -X POST http://localhost:8080/documents \
  -H "Content-Type: application/json" \
  -d @docs/sample_document.json
```

Ask a grounded question:

```bash
curl -X POST http://localhost:8080/ask \
  -H "Content-Type: application/json" \
  -d '{"question":"Which Google Cloud services does this application use?"}'
```

Run the agent router:

```bash
curl -X POST http://localhost:8080/agent \
  -H "Content-Type: application/json" \
  -d '{"instruction":"Summarize the available source material."}'
```

Run evaluation:

```bash
curl -X POST http://localhost:8080/evaluate
```

Without Google Cloud environment variables, the app uses a deterministic local fallback model so the API, retrieval, and evaluation flow can be tested without cloud credentials.

## Deploy to Cloud Run

1. Install and authenticate the Google Cloud CLI.
2. Create or choose a Google Cloud project with billing enabled.
3. Export deployment variables:

```bash
export GOOGLE_CLOUD_PROJECT="your-project-id"
export GOOGLE_CLOUD_LOCATION="us-central1"
export STORAGE_BUCKET="your-unique-rag-artifacts-bucket"
export SERVICE_NAME="vertex-agentic-rag"
export VERTEX_MODEL="gemini-2.5-flash"
```

4. Deploy:

```bash
chmod +x scripts/deploy_cloud_run.sh
./scripts/deploy_cloud_run.sh
```

The script enables required services, creates the Cloud Storage bucket if needed, and deploys the FastAPI service to Cloud Run.

## Key Endpoints

- `GET /health` - readiness check.
- `POST /documents` - store a document artifact.
- `GET /documents` - list available documents.
- `POST /ask` - retrieve context and generate a grounded answer.
- `POST /agent` - route an instruction through the LangGraph agent workflow.
- `POST /evaluate` - run golden evaluation cases and store results.

## Google Cloud References

- [Vertex AI SDK documentation](https://docs.cloud.google.com/vertex-ai/docs/python-sdk/use-vertex-ai-sdk)
- [Google Gen AI SDK for Vertex AI](https://cloud.google.com/vertex-ai/generative-ai/docs/sdks/overview)
- [Deploy Python FastAPI to Cloud Run](https://docs.cloud.google.com/run/docs/quickstarts/build-and-deploy/deploy-python-fastapi-service)
- [Cloud Run logging](https://cloud.google.com/run/docs/logging)
- [Python Cloud Logging setup](https://docs.cloud.google.com/logging/docs/setup/python)
