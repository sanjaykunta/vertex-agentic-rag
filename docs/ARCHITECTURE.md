# Architecture

## Goal

This project provides a cloud-native retrieval augmented generation service with managed model access, containerized serving, durable artifacts, observability, and evaluation.

## Runtime Components

| Component | Responsibility |
| --- | --- |
| FastAPI | HTTP API for document ingestion, question answering, health checks, and evaluation. |
| RAG Agent | Coordinates document loading, retrieval, Gemini generation, citations, routing decisions, and tool traces. |
| LangGraph StateGraph | Defines the agent workflow as router, tool, and terminal graph nodes with conditional edges. |
| Agent Router | Classifies instructions and chooses one of the available graph nodes: Q&A, summary, citation explanation, source listing, or evaluation. |
| Retriever | Splits documents into chunks and ranks them using deterministic token overlap. This keeps the service dependency-light and testable. |
| Vertex AI Gemini | Generates final grounded answers from retrieved context. |
| Cloud Storage | Stores uploaded source documents and evaluation outputs. |
| Cloud Run | Hosts the stateless API container. |
| Cloud Logging | Captures structured app logs and request logs for operational review. |

## Request Flow

```mermaid
sequenceDiagram
    participant Client
    participant API as FastAPI
    participant Agent as RAG Agent
    participant GCS as Cloud Storage
    participant Gemini as Vertex AI Gemini
    participant Logs as Cloud Logging

    Client->>API: POST /ask
    API->>Agent: question
    Agent->>GCS: load document artifacts
    Agent->>Agent: retrieve top chunks
    Agent->>Gemini: prompt with grounded context
    Gemini-->>Agent: answer
    Agent->>Logs: structured metadata
    Agent-->>API: answer, citations, tool_trace
    API-->>Client: response
```

## Agent Tool Flow

```mermaid
flowchart LR
    Instruction["User instruction"] --> Router["Agent Router"]
    Router --> Edge["LangGraph conditional edge"]
    Edge --> QA["answer_question"]
    Edge --> Summary["summarize_corpus"]
    Edge --> Citations["explain_citations"]
    Edge --> Sources["list_sources"]
    Edge --> Eval["run_evaluation"]
    QA --> Response["AgentResponse"]
    Summary --> Response
    Citations --> Response
    Sources --> Response
    Eval --> Response
```

The direct `/ask` endpoint remains a fixed RAG path. The `/agent` endpoint is the agentic entry point: it invokes a compiled LangGraph `StateGraph`, inspects the instruction in the router node, follows a conditional edge to the selected tool node, executes that node, and returns both `decision_trace` and `tool_trace`.

## Evaluation Design

The evaluation endpoint accepts cases containing:

- `question`
- `expected_terms`
- optional `reference_answer`

The service asks the agent each question and computes a simple factual coverage score from expected term matches. This is intentionally transparent and easy to extend. A stronger next version could add:

- Vertex AI embeddings for semantic retrieval.
- LLM-as-judge rubric scoring through Vertex AI.
- BigQuery storage for experiment history.
- Cloud Monitoring dashboards and alerting policies.

## Cloud Security Notes

For production, prefer authenticated Cloud Run access and least-privilege service accounts. The runtime service account needs:

- `roles/aiplatform.user` for Vertex AI Gemini calls.
- `roles/storage.objectAdmin` scoped to the artifact bucket.
- Cloud Logging write access, usually available through the default Cloud Run runtime configuration.

## Engineering Notes

The service includes explicit runtime boundaries, deployment shape, storage, evaluation, and observability. Those pieces make the system easier to operate, inspect, and extend beyond a single prompt call.
