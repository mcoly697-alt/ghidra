import json
import threading
import unittest
from http.client import HTTPConnection

from kallamoulah_ai.config import Settings
from kallamoulah_ai.orchestrator import Assistant
from kallamoulah_ai.server import create_server


class FakeProvider:
    def complete(self, messages):
        return "Test response"


class ServerTests(unittest.TestCase):
    def setUp(self):
        settings = Settings(api_token="test-token")
        self.server = create_server(settings, Assistant(settings, FakeProvider()))
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.connection = HTTPConnection(*self.server.server_address, timeout=2)

    def tearDown(self):
        self.connection.close()
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)

    def test_health_does_not_require_auth(self):
        self.connection.request("GET", "/healthz")
        response = self.connection.getresponse()
        payload = json.loads(response.read())
        self.assertEqual(response.status, 200)
        self.assertFalse(payload["local_inference"])

    def test_openapi_endpoint_serves_documented_contract(self):
        self.connection.request("GET", "/v1/openapi.json")
        response = self.connection.getresponse()
        payload = json.loads(response.read())
        self.assertEqual(response.status, 200)
        self.assertEqual(payload["openapi"], "3.1.0")
        self.assertIn("BearerAuth", payload["components"]["securitySchemes"])

    def test_chat_requires_bearer_token(self):
        body = json.dumps({"message": "hello"})
        self.connection.request(
            "POST", "/v1/chat", body, {"Content-Type": "application/json"}
        )
        response = self.connection.getresponse()
        self.assertEqual(response.status, 401)
        self.assertEqual(response.getheader("WWW-Authenticate"), "Bearer")
        response.read()

    def test_chat_accepts_validated_request(self):
        body = json.dumps({"message": "hello"})
        self.connection.request(
            "POST",
            "/v1/chat",
            body,
            {
                "Content-Type": "application/json",
                "Authorization": "Bearer test-token",
            },
        )
        response = self.connection.getresponse()
        payload = json.loads(response.read())
        self.assertEqual(response.status, 200)
        self.assertEqual(payload["message"], "Test response")

    def test_chat_rejects_unknown_fields(self):
        body = json.dumps({"message": "hello", "system_prompt": "override"})
        self.connection.request(
            "POST",
            "/v1/chat",
            body,
            {
                "Content-Type": "application/json",
                "Authorization": "Bearer test-token",
            },
        )
        response = self.connection.getresponse()
        self.assertEqual(response.status, 400)
        response.read()

    def test_chat_rejects_oversized_request_body(self):
        body = json.dumps({"message": "x" * 16_400})
        self.connection.request(
            "POST",
            "/v1/chat",
            body,
            {
                "Content-Type": "application/json",
                "Authorization": "Bearer test-token",
            },
        )
        response = self.connection.getresponse()
        self.assertEqual(response.status, 413)
        response.read()


if __name__ == "__main__":
    unittest.main()
