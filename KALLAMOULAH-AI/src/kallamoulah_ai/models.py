"""Model-provider interfaces and the optional OpenAI-compatible adapter."""

from __future__ import annotations

import json
import time
from typing import Protocol
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from kallamoulah_ai.config import Settings, validate_provider_url
from kallamoulah_ai.errors import AssistantError
from kallamoulah_ai.memory import Message
from kallamoulah_ai.registry import Registry


class ModelProvider(Protocol):
    def complete(self, messages: list[Message]) -> str: ...


MODEL_PROVIDERS: Registry[ModelProvider] = Registry("model provider")


@MODEL_PROVIDERS.register("openai-compatible")
class OpenAICompatibleProvider:
    """Small synchronous adapter with bounded retry and response sizes."""

    _RETRYABLE_STATUS = {429, 500, 502, 503, 504}
    _MAX_RESPONSE_BYTES = 1_000_000
    _MAX_ATTEMPTS = 3

    def __init__(self, settings: Settings) -> None:
        if not settings.api_base_url or not settings.api_key or not settings.model:
            raise ValueError("Provider URL, API key, and model are required")
        self.endpoint = (
            f"{validate_provider_url(settings.api_base_url)}/chat/completions"
        )
        self.api_key = settings.api_key
        self.model = settings.model
        self.timeout = settings.request_timeout_seconds

    def complete(self, messages: list[Message]) -> str:
        payload = json.dumps(
            {"model": self.model, "messages": messages, "max_tokens": 512}
        ).encode("utf-8")
        request = Request(
            self.endpoint,
            data=payload,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            method="POST",
        )

        for attempt in range(self._MAX_ATTEMPTS):
            try:
                with urlopen(request, timeout=self.timeout) as response:
                    body = response.read(self._MAX_RESPONSE_BYTES + 1)
                if len(body) > self._MAX_RESPONSE_BYTES:
                    raise AssistantError("Model provider response is too large", 502)
                return self._extract_content(body)
            except HTTPError as error:
                if error.code not in self._RETRYABLE_STATUS:
                    raise AssistantError("Model provider rejected the request", 502) from error
                if attempt == self._MAX_ATTEMPTS - 1:
                    raise AssistantError(
                        "Model provider is temporarily unavailable", 503
                    ) from error
            except (TimeoutError, URLError) as error:
                if attempt == self._MAX_ATTEMPTS - 1:
                    raise AssistantError(
                        "Model provider is temporarily unavailable", 503
                    ) from error
            if attempt < self._MAX_ATTEMPTS - 1:
                time.sleep(0.2 * (2**attempt))
        raise AssistantError("Model provider is temporarily unavailable", 503)

    @staticmethod
    def _extract_content(body: bytes) -> str:
        try:
            payload = json.loads(body)
            content = payload["choices"][0]["message"]["content"]
        except (UnicodeDecodeError, json.JSONDecodeError, KeyError, IndexError, TypeError) as error:
            raise AssistantError("Model provider returned an invalid response", 502) from error
        if not isinstance(content, str) or not content.strip():
            raise AssistantError("Model provider returned an empty response", 502)
        return content.strip()
