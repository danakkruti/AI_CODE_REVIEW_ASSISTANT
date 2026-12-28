import unittest
from unittest.mock import patch

from backend.app.review_service import create_review


class ReviewServiceTests(unittest.TestCase):
    def test_local_review_does_not_call_ai(self) -> None:
        with patch("backend.app.review_service.review_with_ai") as review_with_ai:
            result = create_review("eval(user_input)", "example.py")

        review_with_ai.assert_not_called()
        self.assertEqual(result["reviewer"], "local-rules")
        self.assertEqual(result["summary"]["total"], 1)

    def test_ai_review_combines_local_and_ai_findings(self) -> None:
        with patch(
            "backend.app.review_service.review_with_ai", return_value=[]
        ) as review_with_ai:
            result = create_review("eval(user_input)", "example.py", use_ai=True)

        review_with_ai.assert_called_once_with("eval(user_input)", "example.py")
        self.assertEqual(result["reviewer"], "ai-and-local-rules")
        self.assertEqual(result["summary"]["total"], 1)


if __name__ == "__main__":
    unittest.main()
