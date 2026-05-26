#!/usr/bin/env bash
set -euo pipefail

: "${GOOGLE_CLOUD_PROJECT:?Set GOOGLE_CLOUD_PROJECT}"
: "${GOOGLE_CLOUD_LOCATION:=us-central1}"
: "${STORAGE_BUCKET:?Set STORAGE_BUCKET}"
: "${SERVICE_NAME:=vertex-agentic-rag}"
: "${VERTEX_MODEL:=gemini-2.5-flash}"

gcloud config set project "${GOOGLE_CLOUD_PROJECT}"

gcloud services enable \
  aiplatform.googleapis.com \
  artifactregistry.googleapis.com \
  cloudbuild.googleapis.com \
  logging.googleapis.com \
  run.googleapis.com \
  storage.googleapis.com

if ! gcloud storage buckets describe "gs://${STORAGE_BUCKET}" >/dev/null 2>&1; then
  gcloud storage buckets create "gs://${STORAGE_BUCKET}" \
    --location="${GOOGLE_CLOUD_LOCATION}" \
    --uniform-bucket-level-access
fi

gcloud run deploy "${SERVICE_NAME}" \
  --source . \
  --region "${GOOGLE_CLOUD_LOCATION}" \
  --allow-unauthenticated \
  --set-env-vars "GOOGLE_CLOUD_PROJECT=${GOOGLE_CLOUD_PROJECT},GOOGLE_CLOUD_LOCATION=${GOOGLE_CLOUD_LOCATION},STORAGE_BUCKET=${STORAGE_BUCKET},VERTEX_MODEL=${VERTEX_MODEL},USE_CLOUD_LOGGING=true"
