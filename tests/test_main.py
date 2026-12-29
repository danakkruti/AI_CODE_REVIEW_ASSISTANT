import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.app.ai_review import Finding
from backend.app.main import create_app


class ReviewApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(create_app())

    def test_local_review_does_not_require_provider_configuration(self) -> None:
        with patch("backend.app.main.ai_is_configured", return_value=False):
            response = self.client.post(
                "/api/reviews",
                json={"filename": "sample.py", "code": "print('hello')"},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["reviewer"], "local-rules")

    def test_invalid_python_syntax_is_reported_as_finding(self) -> None:
        response = self.client.post(
            "/api/reviews",
            json={"filename": "broken.py", "code": "def broken(:", "use_ai": False},
        )

        self.assertEqual(response.status_code, 200)
        syntax_findings = [
            finding for finding in response.json()["findings"]
            if finding["message"].startswith("Python syntax error:")
        ]
        self.assertEqual(len(syntax_findings), 1)
        self.assertEqual(syntax_findings[0]["severity"], "high")
        self.assertEqual(syntax_findings[0]["line"], 1)

    def test_local_review_reports_duplicate_or_naming_findings(self) -> None:
        response = self.client.post(
            "/api/reviews",
            json={
                "filename": "sample.py",
                "code": "def BadName():\n    tmp = 1\n    return tmp",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertGreater(response.json()["summary"]["total"], 0)

    def test_review_calls_openai_engine(self) -> None:
        finding = Finding(
            "maintainability",
            "medium",
            1,
            "Improve the name.",
            "Use a descriptive name.",
        )
        with (
            patch("backend.app.main.ai_is_configured", return_value=True),
            patch(
                "backend.app.review_service.review_with_ai",
                return_value=[finding],
            ),
        ):
            response = self.client.post(
                "/api/reviews",
                json={
                    "filename": "sample.py",
                    "code": "def x(): pass",
                    "use_ai": True,
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["reviewer"], "ai-and-local-rules")
        self.assertEqual(response.json()["summary"]["total"], 1)

    def test_ai_review_requires_provider_configuration(self) -> None:
        with patch("backend.app.main.ai_is_configured", return_value=False):
            response = self.client.post(
                "/api/reviews",
                json={
                    "filename": "sample.py",
                    "code": "print('hello')",
                    "use_ai": True,
                },
            )

        self.assertEqual(response.status_code, 503)
        self.assertIn("provider settings", response.json()["detail"])

    def test_upload_rejects_unsupported_file_types(self) -> None:
        response = self.client.post(
            "/api/reviews/upload",
            files={"file": ("sample.txt", b"print('hello')")},
        )
        self.assertEqual(response.status_code, 415)

    def test_upload_runs_local_review(self) -> None:
        response = self.client.post(
            "/api/reviews/upload",
            files={"file": ("sample.py", b"def BadName():\n    tmp = 1")},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["reviewer"], "local-rules")
        self.assertGreater(response.json()["summary"]["total"], 0)

    def test_browser_interface_is_served(self) -> None:
        response = self.client.get("/")
        script = self.client.get("/app.js")

        self.assertEqual(response.status_code, 200)
        self.assertIn("AI Code Review Assistant", response.text)
        self.assertEqual(script.status_code, 200)
        self.assertIn("/api/reviews", script.text)


if __name__ == "__main__":
    unittest.main()
