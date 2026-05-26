import json
from datetime import datetime, timezone
from pathlib import Path

from google.cloud import storage

from app.config import Settings
from app.models import DocumentIn, DocumentOut


class ArtifactStore:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.local_root = Path(".artifacts")
        self.local_root.mkdir(exist_ok=True)

    def put_document(self, document: DocumentIn) -> DocumentOut:
        payload = document.model_dump_json(indent=2).encode("utf-8")
        object_name = f"documents/{document.document_id}.json"
        stored_at = datetime.now(timezone.utc)

        if self.settings.storage_bucket:
            client = storage.Client(project=self.settings.google_cloud_project or None)
            bucket = client.bucket(self.settings.storage_bucket)
            blob = bucket.blob(object_name)
            blob.upload_from_string(payload, content_type="application/json")
            storage_uri = f"gs://{self.settings.storage_bucket}/{object_name}"
        else:
            path = self.local_root / object_name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(payload)
            storage_uri = str(path)

        return DocumentOut(
            document_id=document.document_id,
            title=document.title,
            bytes_stored=len(payload),
            stored_at=stored_at,
            storage_uri=storage_uri,
        )

    def list_documents(self) -> list[DocumentIn]:
        if self.settings.storage_bucket:
            client = storage.Client(project=self.settings.google_cloud_project or None)
            bucket = client.bucket(self.settings.storage_bucket)
            docs: list[DocumentIn] = []
            for blob in bucket.list_blobs(prefix="documents/"):
                if blob.name.endswith(".json"):
                    docs.append(DocumentIn.model_validate_json(blob.download_as_text()))
            return docs

        docs = []
        for path in sorted((self.local_root / "documents").glob("*.json")):
            docs.append(DocumentIn.model_validate(json.loads(path.read_text(encoding="utf-8"))))
        return docs

    def put_evaluation(self, name: str, payload: str) -> str:
        object_name = f"evaluations/{name}.json"
        if self.settings.storage_bucket:
            client = storage.Client(project=self.settings.google_cloud_project or None)
            bucket = client.bucket(self.settings.storage_bucket)
            bucket.blob(object_name).upload_from_string(payload, content_type="application/json")
            return f"gs://{self.settings.storage_bucket}/{object_name}"

        path = self.local_root / object_name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(payload, encoding="utf-8")
        return str(path)
