import os
import unittest
from unittest.mock import patch

from kallamoulah_ai.config import Settings, validate_provider_url


class SettingsTests(unittest.TestCase):
    def test_loopback_defaults_do_not_enable_remote_model_or_memory(self):
        with patch.dict(os.environ, {}, clear=True):
            settings = Settings.from_env()
        self.assertEqual(settings.host, "127.0.0.1")
        self.assertFalse(settings.memory_enabled)
        self.assertIsNone(settings.api_base_url)

    def test_non_loopback_bind_requires_token(self):
        with patch.dict(os.environ, {"KALLAMOULAH_HOST": "0.0.0.0"}, clear=True):
            with self.assertRaisesRegex(ValueError, "API_TOKEN is required"):
                Settings.from_env()

    def test_provider_configuration_requires_key_and_model(self):
        environment = {
            "KALLAMOULAH_API_BASE_URL": "https://api.example.test/v1",
        }
        with patch.dict(os.environ, environment, clear=True):
            with self.assertRaisesRegex(ValueError, "API_KEY and KALLAMOULAH_MODEL"):
                Settings.from_env()

    def test_non_loopback_http_provider_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "HTTPS is required"):
            validate_provider_url("http://model.example.test/v1")

    def test_local_http_provider_is_allowed_and_normalized(self):
        self.assertEqual(
            validate_provider_url("http://127.0.0.1:11434/v1/"),
            "http://127.0.0.1:11434/v1",
        )

    def test_provider_url_credentials_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "without credentials"):
            validate_provider_url("https://user:pass@api.example.test/v1")


if __name__ == "__main__":
    unittest.main()
