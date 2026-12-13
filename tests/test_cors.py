"""Regression checks for local browser access using the production middleware."""
import unittest

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import app


LOCAL_ORIGINS = (
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
)


class LocalCorsTests(unittest.TestCase):
    def setUp(self):
        # These read-only routes need no startup services or external credentials.
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def test_defaults_allow_both_loopback_hostnames(self):
        defaults = Settings(_env_file=None)
        for origin in LOCAL_ORIGINS:
            with self.subTest(origin=origin):
                self.assertIn(origin, defaults.cors_origins_list)

    def test_case_responses_allow_local_origins(self):
        for origin in LOCAL_ORIGINS:
            with self.subTest(origin=origin):
                response = self.client.get("/api/cases", headers={"Origin": origin})
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.headers.get("access-control-allow-origin"), origin)
                self.assertIsInstance(response.json(), list)

    def test_post_preflights_allow_local_origins_and_provider_header(self):
        for origin in LOCAL_ORIGINS:
            with self.subTest(origin=origin):
                response = self.client.options("/api/report", headers={
                    "Origin": origin,
                    "Access-Control-Request-Method": "POST",
                    "Access-Control-Request-Headers": "content-type,x-llm-provider",
                })
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.headers.get("access-control-allow-origin"), origin)

    def test_unlisted_origin_get_is_not_allowed(self):
        response = self.client.get("/api/cases", headers={"Origin": "https://unlisted.example"})
        self.assertNotIn("access-control-allow-origin", response.headers)

    def test_unlisted_origin_preflight_is_rejected(self):
        response = self.client.options("/api/report", headers={
            "Origin": "https://unlisted.example",
            "Access-Control-Request-Method": "POST",
        })
        self.assertEqual(response.status_code, 400)
        self.assertNotIn("access-control-allow-origin", response.headers)


if __name__ == "__main__":
    unittest.main()
