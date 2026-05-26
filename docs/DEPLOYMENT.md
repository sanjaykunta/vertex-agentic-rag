# Deployment

## Prerequisites

- Google Cloud project with billing enabled.
- Google Cloud CLI installed and authenticated.
- Permissions to enable services, create a Cloud Storage bucket, and deploy Cloud Run services.

## One-command Deployment

```bash
export GOOGLE_CLOUD_PROJECT="your-project-id"
export GOOGLE_CLOUD_LOCATION="us-central1"
export STORAGE_BUCKET="your-unique-rag-artifacts-bucket"
export SERVICE_NAME="vertex-agentic-rag"
export VERTEX_MODEL="gemini-2.5-flash"

./scripts/deploy_cloud_run.sh
```

## Manual Deployment

```bash
gcloud services enable \
  aiplatform.googleapis.com \
  cloudbuild.googleapis.com \
  logging.googleapis.com \
  run.googleapis.com \
  storage.googleapis.com

gcloud storage buckets create "gs://${STORAGE_BUCKET}" \
  --location="${GOOGLE_CLOUD_LOCATION}" \
  --uniform-bucket-level-access

gcloud run deploy "${SERVICE_NAME}" \
  --source . \
  --region "${GOOGLE_CLOUD_LOCATION}" \
  --allow-unauthenticated \
  --set-env-vars "GOOGLE_CLOUD_PROJECT=${GOOGLE_CLOUD_PROJECT},GOOGLE_CLOUD_LOCATION=${GOOGLE_CLOUD_LOCATION},STORAGE_BUCKET=${STORAGE_BUCKET},VERTEX_MODEL=${VERTEX_MODEL},USE_CLOUD_LOGGING=true"
```

## Smoke Test

```bash
SERVICE_URL="$(gcloud run services describe "${SERVICE_NAME}" \
  --region "${GOOGLE_CLOUD_LOCATION}" \
  --format='value(status.url)')"

curl "${SERVICE_URL}/health"
curl -X POST "${SERVICE_URL}/documents" \
  -H "Content-Type: application/json" \
  -d @docs/sample_document.json
curl -X POST "${SERVICE_URL}/ask" \
  -H "Content-Type: application/json" \
  -d '{"question":"How is evaluation handled?"}'
curl -X POST "${SERVICE_URL}/agent" \
  -H "Content-Type: application/json" \
  -d '{"instruction":"List the available sources."}'
curl -X POST "${SERVICE_URL}/evaluate"
```
