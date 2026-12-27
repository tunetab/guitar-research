"""Explicit Astra configuration; no model or endpoint fallback."""

import os
from dataclasses import dataclass
from urllib.parse import urlparse


@dataclass(frozen=True)
class AstraConfig:
    model_id: str
    endpoint: str
    api_key: str

    @classmethod
    def from_env(cls):
        model = os.getenv("ASTRA_MODEL_ID", "").strip()
        endpoint = os.getenv("ASTRA_CHAT_COMPLETIONS_URL", "").strip()
        key = os.getenv("ASTRA_API_KEY", "").strip()
        if not model or not endpoint or not key:
            raise ValueError("Set ASTRA_MODEL_ID, ASTRA_CHAT_COMPLETIONS_URL and ASTRA_API_KEY")
        url = urlparse(endpoint)
        if url.scheme != "https" or not url.netloc or url.username or url.password or url.query:
            raise ValueError("Astra endpoint must be an HTTPS URL without credentials or query")
        return cls(model, endpoint, key)
