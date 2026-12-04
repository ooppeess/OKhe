import unittest
from fastapi.testclient import TestClient
from app.main import app


class BootstrapTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app, base_url="http://127.0.0.1")
        self.addCleanup(self.client.close)

    def test_health_is_not_business_readiness(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {"status": "ok", "phase": 1, "analysis_ready": False},
        )

    def test_page_and_local_css(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("尚未开放", response.text)
        self.assertNotIn("https://", response.text)
        self.assertNotIn("http://", response.text)
        self.assertEqual(self.client.get("/static/css/app.css").status_code, 200)

    def test_old_and_write_routes_not_exposed(self):
        self.assertEqual(self.client.post("/api/upload").status_code, 403)
        self.assertEqual(self.client.post("/api/analyze").status_code, 403)
        self.assertEqual(self.client.get("/docs").status_code, 404)

    def test_untrusted_host_rejected(self):
        response = self.client.get("/api/health", headers={"Host": "example.invalid"})
        self.assertEqual(response.status_code, 400)


if __name__ == "__main__":
    unittest.main()
