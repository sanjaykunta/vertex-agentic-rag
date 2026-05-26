import json
import logging
import sys
from typing import Any

from app.config import Settings


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "severity": record.levelname,
            "message": record.getMessage(),
            "logger": record.name,
        }
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        if hasattr(record, "extra"):
            payload["extra"] = record.extra
        return json.dumps(payload)


def configure_logging(settings: Settings) -> None:
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    root.handlers.clear()

    if settings.use_cloud_logging:
        try:
            import google.cloud.logging

            client = google.cloud.logging.Client(project=settings.google_cloud_project or None)
            client.setup_logging(log_level=logging.INFO)
            return
        except Exception:
            # Fall back to structured stdout so Cloud Run still ingests logs.
            pass

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    root.addHandler(handler)
