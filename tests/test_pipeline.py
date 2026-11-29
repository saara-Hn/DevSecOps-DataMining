"""Tests de bout en bout : dépôt, trois agents, verdict, code de sortie, interface."""

import contextlib
import http.client
import io
import json
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

import orchestrator
from app import create_server
from config import DEMO_DIR, EXIT_CODES, SECURITY_MODEL
from orchestrator import Orchestrator, save_results
from tests.helpers import SAFE, VULNERABLE

HAS_MODEL = (SECURITY_MODEL / "model.safetensors").exists()


@unittest.skipUnless(HAS_MODEL, "poids de CodeBERT absents")
class TestPipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pipeline = Orchestrator()

    def test_demo_verdicts(self):
        expected = {
            "1_code_sain": "PASS",
            "2_code_mixte": "REVIEW",
            "3_code_dangereux": "BLOCK",
            "4_hors_perimetre": "NOT_READY",
        }
        for name, verdict in expected.items():
            with self.subTest(name):
                result = self.pipeline.analyze_path(DEMO_DIR / name)
                self.assertEqual(result["decision"], verdict)
                self.assertEqual(result["exit_code"], EXIT_CODES[verdict])

    def test_only_pass_has_exit_code_zero(self):
        self.assertEqual([k for k, v in EXIT_CODES.items() if v == 0], ["PASS"])

    def test_corrupt_file_is_not_ready(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "a.c").write_text(SAFE)
            (Path(folder) / "b.c").write_text("int f( {{{{ ")
            result = self.pipeline.analyze_path(folder)
        self.assertEqual(result["decision"], "NOT_READY")

    def test_snippets(self):
        text = self.pipeline.analyze_code("pas du code")
        self.assertEqual(text["decision"], "NOT_READY")
        vulnerable = self.pipeline.analyze_code(VULNERABLE)
        self.assertIn(vulnerable["decision"], ("REVIEW", "BLOCK"))

    def test_one_result_file_per_agent(self):
        with tempfile.TemporaryDirectory() as folder:
            save_results(self.pipeline.analyze_code(SAFE), Path(folder))
            names = {p.name for p in Path(folder).iterdir()}
        self.assertEqual(names, {
            "quality_result.json", "security_result.json",
            "decision_result.json", "pipeline_result.json",
        })

    def test_command_line_errors_stop_deployment(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(orchestrator.main(["dossier_absent"]), 2)
            with mock.patch(
                "orchestrator.Orchestrator", side_effect=FileNotFoundError("x")
            ):
                self.assertEqual(orchestrator.main(["."]), 2)

    def test_web_interface(self):
        server = create_server(0, self.pipeline)
        port = server.server_address[1]
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)

        def call(method, path, body=None, **headers):
            connection = http.client.HTTPConnection("127.0.0.1", port, timeout=60)
            if body is not None:
                headers.setdefault("Content-Type", "application/json")
            connection.request(method, path, body, headers)
            response = connection.getresponse()
            content = response.read()
            connection.close()
            return response.status, content

        good = json.dumps({"mode": "code", "value": SAFE})
        outside = json.dumps({"mode": "demo", "value": "../agents"})

        with tempfile.TemporaryDirectory() as folder, \
                mock.patch("app.RESULTS_DIR", Path(folder)):
            self.assertEqual(call("GET", "/")[0], 200)
            status, body = call("POST", "/api/analyze", good)
            self.assertEqual(status, 200)
            self.assertEqual(
                json.loads(body)["agents"]["quality"]["status"], "completed"
            )
            self.assertEqual(call("POST", "/api/analyze", outside)[0], 400)
            self.assertEqual(call("POST", "/api/analyze", "{}")[0], 400)
            self.assertEqual(call("GET", "/", Host="evil.example")[0], 403)
            self.assertEqual(
                call("POST", "/api/analyze", good, Origin="http://evil.example")[0], 403
            )


if __name__ == "__main__":
    unittest.main()
