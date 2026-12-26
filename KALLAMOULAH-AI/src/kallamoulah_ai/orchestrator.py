"""Conversation orchestration and provider selection."""

from __future__ import annotations

import uuid

from kallamoulah_ai.config import Settings
from kallamoulah_ai.errors import AssistantError
from kallamoulah_ai.memory import ConversationMemory, Message
from kallamoulah_ai.models import MODEL_PROVIDERS, ModelProvider

SYSTEM_PROMPT = (
    "You are KALLAMOULAH AI, a helpful assistant. Be clear about uncertainty "
    "and do not claim to have used tools or device capabilities that are not "
    "available in this conversation."
)
MAX_MESSAGE_CHARS = 12_000


class Assistant:
    def __init__(
        self,
        settings: Settings,
        provider: ModelProvider | None = None,
        memory: ConversationMemory | None = None,
    ) -> None:
        self.provider = provider
        if self.provider is None and settings.api_base_url:
            self.provider = MODEL_PROVIDERS.create(
                "openai-compatible", settings
            )
        self.memory = memory or ConversationMemory(settings.memory_enabled)

    def chat(self, message: str, session_id: str | None = None) -> dict[str, str | None]:
        if not isinstance(message, str) or not message.strip():
            raise AssistantError("message must be a non-empty string", 400)
        if len(message) > MAX_MESSAGE_CHARS:
            raise AssistantError("message exceeds the maximum length", 413)
        session_id = session_id or str(uuid.uuid4())
        if self.provider is None:
            raise AssistantError("No model provider is configured", 503)

        messages: list[Message] = [{"role": "system", "content": SYSTEM_PROMPT}]
        messages.extend(self.memory.get(session_id))
        messages.append({"role": "user", "content": message.strip()})
        response = self.provider.complete(messages)
        self.memory.add_exchange(session_id, message.strip(), response)
        return {
            "conversation_id": session_id if self.memory.enabled else None,
            "message": response,
        }
