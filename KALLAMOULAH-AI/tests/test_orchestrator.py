import unittest

from kallamoulah_ai.config import Settings
from kallamoulah_ai.errors import AssistantError
from kallamoulah_ai.memory import ConversationMemory
from kallamoulah_ai.orchestrator import Assistant


class FakeProvider:
    def __init__(self):
        self.calls = []

    def complete(self, messages):
        self.calls.append(messages)
        return "A safe answer"


class AssistantTests(unittest.TestCase):
    def test_no_provider_returns_explicit_unavailable_error(self):
        assistant = Assistant(Settings())
        with self.assertRaisesRegex(AssistantError, "No model provider"):
            assistant.chat("hello")

    def test_memory_is_off_by_default(self):
        provider = FakeProvider()
        assistant = Assistant(Settings(), provider=provider)
        result = assistant.chat("hello")
        self.assertIsNone(result["conversation_id"])
        self.assertEqual([message["role"] for message in provider.calls[0]], [
            "system",
            "user",
        ])

    def test_enabled_memory_keeps_bounded_conversation_history(self):
        memory = ConversationMemory(enabled=True, max_exchanges=1)
        provider = FakeProvider()
        assistant = Assistant(Settings(memory_enabled=True), provider, memory)
        first = assistant.chat("first")
        assistant.chat("second", first["conversation_id"])
        roles = [message["role"] for message in provider.calls[-1]]
        self.assertEqual(roles, ["system", "user", "assistant", "user"])
        self.assertEqual(provider.calls[-1][-2]["content"], "A safe answer")

    def test_message_length_is_rejected_before_provider_call(self):
        provider = FakeProvider()
        assistant = Assistant(Settings(), provider=provider)
        with self.assertRaises(AssistantError) as raised:
            assistant.chat("x" * 12_001)
        self.assertEqual(raised.exception.status_code, 413)
        self.assertEqual(provider.calls, [])


if __name__ == "__main__":
    unittest.main()
