import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from app.main import create_app
from test_transactions import HEADER, ROW


class WebTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "synthetic.sqlite3"
        self.client = TestClient(create_app(self.path), base_url="http://127.0.0.1")
        self.addCleanup(self.client.close)
        self.headers = {"X-OKhe-Token": self.client.get("/api/session").json()["token"]}

    def test_import_round_trip(self):
        response = self.client.post("/api/cases", json={"name":"Synthetic"}, headers=self.headers)
        self.assertEqual(response.status_code, 201)
        key = response.json()["id"]
        url = "/api/cases/" + key
        result = self.client.post(url + "/import", content=(HEADER+"\n"+ROW).encode(),
                                  headers={**self.headers,"Content-Type":"application/octet-stream",
                                           "X-Filename":"synthetic.txt"})
        self.assertEqual(result.status_code, 200)
        with TestClient(create_app(self.path), base_url="http://127.0.0.1") as reopened:
            self.assertEqual(reopened.get(url+"/transactions").json()["rows"][0]["amount_yuan"],"220.00")

    def test_origin_and_token(self):
        self.assertEqual(self.client.post("/api/cases",json={"name":"Synthetic"}).status_code,403)
        self.assertEqual(self.client.post("/api/cases",json={"name":"Synthetic"},
            headers={**self.headers,"Origin":"https://example.invalid"}).status_code,403)

    def test_missing_case(self):
        self.assertEqual(self.client.get("/api/cases/missing/transactions").status_code,404)

    def test_local_script(self):
        self.assertEqual(self.client.get("/static/js/workbench.js").status_code,200)
