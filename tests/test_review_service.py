import unittest
from unittest.mock import patch

from backend.app.ai_review import Finding
from backend.app.review_service import create_review


class ReviewServiceTests(unittest.TestCase):
    def test_local_review_detects_python_quality_issues(self) -> None:
        result = create_review("def BadName():\n    tmp = 1\n", "example.py")

        self.assertEqual(result["reviewer"], "local-rules")
        self.assertGreaterEqual(result["summary"]["total"], 1)
        self.assertTrue(
            any(
                "does not follow snake_case" in finding["message"]
                or "Variable name 'tmp'" in finding["message"]
                for finding in result["findings"]
            )
        )

    def test_local_review_does_not_call_ai(self) -> None:
        with patch(
            "backend.app.review_service.review_with_ai"
        ) as review_with_ai:
            result = create_review("def example():\n    return 1\n", "example.py")

        review_with_ai.assert_not_called()
        self.assertEqual(result["summary"]["total"], 0)

    def test_openai_review_combines_with_local_findings(self) -> None:
        finding = Finding(
            "maintainability", "medium", 1, "Use a descriptive name.", "Rename it."
        )
        with patch(
            "backend.app.review_service.review_with_ai", return_value=[finding]
        ) as review_with_ai:
            result = create_review("def example():\n    return 1\n", "example.py", use_ai=True)

        review_with_ai.assert_called_once_with("def example():\n    return 1\n", "example.py")
        self.assertEqual(result["reviewer"], "ai-and-local-rules")
        self.assertEqual(result["summary"]["total"], 1)
        self.assertEqual(result["findings"][0]["message"], "Use a descriptive name.")


if __name__ == "__main__":
    unittest.main()
