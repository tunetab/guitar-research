"""Explicit, single-request JSON adapter for a configured compatible Astra endpoint."""

import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .config import AstraConfig


class AstraProvider:
    def __init__(self, config: AstraConfig):
        self.config = config
        self.model = config.model_id

    def respond(self, prompt, context, schema):
        payload = {
            "model": self.model,
            "max_completion_tokens": 8192,
            "messages": [
                {"role": "system", "content": prompt + "\nJSON Schema:\n" + json.dumps(schema)},
                {"role": "user", "content": json.dumps(context, ensure_ascii=False)},
            ],
            "response_format": {"type": "json_object"},
        }
        request = Request(
            self.config.endpoint,
            data=json.dumps(payload).encode(),
            headers={
                "Authorization": "Bearer " + self.config.api_key,
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urlopen(request, timeout=120) as response:
                body = json.load(response)
        except (HTTPError, URLError, TimeoutError, ValueError) as exc:
            raise RuntimeError("Astra request failed; no fallback is configured") from exc
        choices = body.get("choices", [])
        if body.get("model") and body["model"] != self.model:
            raise ValueError("Provider returned a different model identifier")
        if len(choices) != 1 or choices[0].get("finish_reason") != "stop":
            raise ValueError("Astra response incomplete")
        usage = body.get("usage") or {}
        return json.loads(choices[0]["message"]["content"]), {
            "model": body.get("model"),
            "input_tokens": usage.get("prompt_tokens"),
            "output_tokens": usage.get("completion_tokens"),
            "cost": body.get("cost", usage.get("cost")),
        }
