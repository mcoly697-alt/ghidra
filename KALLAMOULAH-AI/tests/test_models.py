import io
import json
import unittest
from urllib.error import HTTPError
from unittest.mock import patch

from kallamoulah_ai.config import Settings
from kallamoulah_ai.errors import AssistantError
from kallamoulah_ai.models import OpenAICompatibleProvider


class ModelProviderTests(unittest.TestCase):
    def setUp(self):
        settings = Settings(
            api_base_url="https://api.example.test/v1",
            api_key="test-key",
            model="test-model",
        )
        self.provider = OpenAICompatibleProvider(settings)

    def test_sends_api_key_server_side_and_extracts_response(self):
        body = json.dumps(
            {"choices": [{"message": {"content": "  answer  "}}]}
        ).encode()
        with patch(
            "kallamoulah_ai.models.urlopen", return_value=io.BytesIO(body)
        ) as urlopen:
            answer = self.provider.complete([{"role": "user", "content": "hello"}])
        request = urlopen.call_args.args[0]
        self.assertEqual(request.get_header("Authorization"), "Bearer test-key")
        self.assertEqual(answer, "answer")

    def test_retries_transient_provider_failure_with_a_bound(self):
        unavailable = HTTPError(
            self.provider.endpoint, 503, "unavailable", None, io.BytesIO()
        )
        body = json.dumps(
            {"choices": [{"message": {"content": "recovered"}}]}
        ).encode()
        with (
            patch(
                "kallamoulah_ai.models.urlopen",
                side_effect=[unavailable, io.BytesIO(body)],
            ) as urlopen,
            patch("kallamoulah_ai.models.time.sleep") as sleep,
        ):
            answer = self.provider.complete([{"role": "user", "content": "hello"}])
        self.assertEqual(answer, "recovered")
        self.assertEqual(urlopen.call_count, 2)
        sleep.assert_called_once_with(0.2)

    def test_permanent_provider_failure_is_not_retried(self):
        rejected = HTTPError(
            self.provider.endpoint, 401, "unauthorized", None, io.BytesIO()
        )
        with patch(
            "kallamoulah_ai.models.urlopen", side_effect=rejected
        ) as urlopen:
            with self.assertRaises(AssistantError) as raised:
                self.provider.complete([{"role": "user", "content": "hello"}])
        self.assertEqual(raised.exception.status_code, 502)
        self.assertEqual(urlopen.call_count, 1)

    def test_invalid_provider_response_is_rejected(self):
        with self.assertRaises(AssistantError) as raised:
            self.provider._extract_content(b'{"choices":[]}')
        self.assertEqual(raised.exception.status_code, 502)


if __name__ == "__main__":
    unittest.main()
