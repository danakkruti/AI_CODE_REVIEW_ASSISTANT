import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.app.main import create_app
from backend.app.reviewer import Finding


class ReviewInputValidationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(create_app())

    def test_upload_rejects_unsupported_file_types(self) -> None:
        for filename in (
            "sample.exe",
            "sample.png",
            "sample.zip",
        ):
            with self.subTest(filename=filename):
                response = self.client.post(
                    "/api/reviews/upload",
                    files={"file": (filename, b"not source code")},
                )

                self.assertEqual(response.status_code, 415)
                self.assertIn("Unsupported file type", response.json()["detail"])

    def test_upload_rejects_empty_source_file(self) -> None:
        for content in (b"", b" \n\t"):
            with self.subTest(content=content):
                response = self.client.post(
                    "/api/reviews/upload",
                    files={"file": ("empty.py", content)},
                )

                self.assertEqual(response.status_code, 422)
                self.assertIn("contains no code", response.json()["detail"])

    def test_review_requires_nonblank_code(self) -> None:
        missing_code = self.client.post(
            "/api/reviews",
            json={"filename": "sample.py", "use_ai": False},
        )
        blank_code = self.client.post(
            "/api/reviews",
            json={"filename": "sample.py", "code": " \n ", "use_ai": False},
        )
        missing_upload = self.client.post("/api/reviews/upload")

        self.assertEqual(missing_code.status_code, 422)
        self.assertEqual(blank_code.status_code, 422)
        self.assertEqual(missing_upload.status_code, 422)
        self.assertIn("required", missing_code.text)
        self.assertIn("must not be blank", blank_code.text)
        self.assertIn("file", missing_upload.text)

    def test_invalid_python_syntax_is_rejected_for_upload_and_json(self) -> None:
        invalid_python_upload = self.client.post(
            "/api/reviews/upload",
            files={"file": ("sample.py", b"def broken(:")},
        )
        invalid_python_json = self.client.post(
            "/api/reviews",
            json={
                "filename": "sample.py",
                "code": "def broken(:",
                "use_ai": False,
            },
        )

        for response in (invalid_python_upload, invalid_python_json):
            self.assertEqual(response.status_code, 422)
            self.assertIn("invalid Python syntax", response.json()["detail"])

    def test_json_rejects_unsupported_filename_and_validates_python_without_filename(self) -> None:
        unsupported = self.client.post(
            "/api/reviews",
            json={"filename": "sample.txt", "code": "value = 1"},
        )
        valid_python_without_filename = self.client.post(
            "/api/reviews",
            json={"code": "value = 1"},
        )

        self.assertEqual(unsupported.status_code, 415)
        self.assertEqual(valid_python_without_filename.status_code, 200)

    def test_upload_rejects_non_utf8_file(self) -> None:
        response = self.client.post(
            "/api/reviews/upload",
            files={"file": ("corrupted.py", b"\xff\xfe\xfa")},
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("unreadable", response.json()["detail"])

    def test_upload_reviews_supported_source_files(self) -> None:
        source_files = (
            ("sample.py", b"print('hello')"),
            ("sample.js", b"function greet(name) { return name; }"),
            ("sample.java", b"class Sample { int greet() { return 1; } }"),
        )
        for filename, code in source_files:
            with self.subTest(filename=filename):
                response = self.client.post(
                    "/api/reviews/upload",
                    files={"file": (filename, code)},
                )

                self.assertEqual(response.status_code, 200, response.text)

    def test_pasted_code_with_ai_disabled_uses_local_rules_only(self) -> None:
        with patch(
            "backend.app.review_service.review_with_ai"
        ) as review_with_ai:
            response = self.client.post(
                "/api/reviews",
                json={
                    "filename": "unsafe.py",
                    "code": "eval(user_input)",
                    "use_ai": False,
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["reviewer"], "local-rules")
        self.assertEqual(response.json()["summary"]["total"], 1)
        review_with_ai.assert_not_called()

    def test_pasted_valid_code_with_ai_disabled_returns_no_findings(self) -> None:
        with patch(
            "backend.app.review_service.review_with_ai"
        ) as review_with_ai:
            response = self.client.post(
                "/api/reviews",
                json={
                    "filename": "clean.py",
                    "code": "def add(left, right):\n    return left + right",
                    "use_ai": False,
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["summary"]["total"], 0)
        self.assertEqual(response.json()["reviewer"], "local-rules")
        review_with_ai.assert_not_called()

    def test_pasted_valid_code_with_ai_enabled_calls_ai(self) -> None:
        with (
            patch("backend.app.main.ai_is_configured", return_value=True),
            patch(
                "backend.app.review_service.review_with_ai", return_value=[]
            ) as review_with_ai,
        ):
            response = self.client.post(
                "/api/reviews",
                json={
                    "filename": "clean.py",
                    "code": "def add(left, right):\n    return left + right",
                    "use_ai": True,
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["summary"]["total"], 0)
        self.assertEqual(response.json()["reviewer"], "ai-and-local-rules")
        review_with_ai.assert_called_once()

    def test_pasted_code_with_ai_enabled_calls_ai_and_combines_findings(self) -> None:
        ai_finding = Finding(
            "maintainability", "low", 1, "AI finding", "Use a safer alternative."
        )
        with (
            patch("backend.app.main.ai_is_configured", return_value=True),
            patch(
                "backend.app.review_service.review_with_ai",
                return_value=[ai_finding],
            ) as review_with_ai,
        ):
            response = self.client.post(
                "/api/reviews",
                json={
                    "filename": "unsafe.py",
                    "code": "eval(user_input)",
                    "use_ai": True,
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["reviewer"], "ai-and-local-rules")
        self.assertEqual(response.json()["summary"]["total"], 2)
        review_with_ai.assert_called_once_with("eval(user_input)", "unsafe.py")

    def test_upload_with_ai_disabled_uses_local_rules_only(self) -> None:
        with patch(
            "backend.app.review_service.review_with_ai"
        ) as review_with_ai:
            response = self.client.post(
                "/api/reviews/upload",
                files={"file": ("unsafe.py", b"eval(user_input)")},
                data={"use_ai": "false"},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["reviewer"], "local-rules")
        self.assertEqual(response.json()["summary"]["total"], 1)
        review_with_ai.assert_not_called()

    def test_upload_valid_python_with_ai_disabled_returns_no_findings(self) -> None:
        with patch(
            "backend.app.review_service.review_with_ai"
        ) as review_with_ai:
            response = self.client.post(
                "/api/reviews/upload",
                files={"file": ("clean.py", b"value = 1")},
                data={"use_ai": "false"},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["summary"]["total"], 0)
        self.assertEqual(response.json()["reviewer"], "local-rules")
        review_with_ai.assert_not_called()

    def test_upload_with_ai_enabled_calls_ai_and_combines_findings(self) -> None:
        java_code = "class Sample { void run() {} }"
        with (
            patch("backend.app.main.ai_is_configured", return_value=True),
            patch(
                "backend.app.review_service.review_with_ai", return_value=[]
            ) as review_with_ai,
        ):
            response = self.client.post(
                "/api/reviews/upload",
                files={"file": ("Sample.java", java_code.encode("utf-8"))},
                data={"use_ai": "true"},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["reviewer"], "ai-and-local-rules")
        review_with_ai.assert_called_once_with(java_code, "Sample.java")

    def test_upload_with_ai_enabled_combines_negative_findings(self) -> None:
        ai_finding = Finding(
            "maintainability", "low", 1, "AI finding", "Use a safer alternative."
        )
        with (
            patch("backend.app.main.ai_is_configured", return_value=True),
            patch(
                "backend.app.review_service.review_with_ai",
                return_value=[ai_finding],
            ) as review_with_ai,
        ):
            response = self.client.post(
                "/api/reviews/upload",
                files={"file": ("unsafe.py", b"eval(user_input)")},
                data={"use_ai": "true"},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["reviewer"], "ai-and-local-rules")
        self.assertEqual(response.json()["summary"]["total"], 2)
        review_with_ai.assert_called_once_with("eval(user_input)", "unsafe.py")


if __name__ == "__main__":
    unittest.main()
