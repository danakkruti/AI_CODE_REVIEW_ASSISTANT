import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from backend.app.ai_review import AIReviewError, _parse_findings
from backend.app.reviewer import review_code, summarize_findings


class ReviewCodeTests(unittest.TestCase):
    def test_detects_dynamic_execution_with_line_number(self) -> None:
        findings = review_code("# safe comment\neval(user_input)")

        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].line, 2)
        self.assertEqual(findings[0].severity, "high")
        self.assertEqual(findings[0].category, "security")

    def test_ignores_placeholder_credentials_and_comments(self) -> None:
        code = '# api_key = "this-is-a-commented-value"\napi_key = "your-api-key-here"'

        self.assertEqual(review_code(code), [])

    def test_detects_credential_and_summarizes(self) -> None:
        findings = review_code('password = "sensitive-value-123"')

        self.assertEqual(len(findings), 1)
        self.assertEqual(summarize_findings(findings)["high"], 1)

    def test_detects_shell_execution_and_bare_except(self) -> None:
        code = "subprocess.run(command, shell=True)\nexcept:"

        findings = review_code(code)

        self.assertEqual([finding.line for finding in findings], [1, 2])

    def test_detects_interpolated_sql(self) -> None:
        findings = review_code('cursor.execute(f"SELECT * FROM users WHERE id={user_id}")')

        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].category, "security")

    def test_applies_rules_from_coding_standards_file(self) -> None:
        standards = {
            "version": 1,
            "languages": ["python"],
            "rules": [
                {
                    "id": "no-print",
                    "category": "quality",
                    "severity": "low",
                    "pattern": r"\bprint\s*\(",
                    "message": "Avoid print statements.",
                    "suggestion": "Use the configured logger.",
                }
            ],
        }
        with tempfile.TemporaryDirectory() as temporary_directory:
            standards_path = Path(temporary_directory) / "standards.json"
            standards_path.write_text(json.dumps(standards), encoding="utf-8")
            with patch(
                "backend.app.reviewer.CODING_STANDARDS_PATH", standards_path
            ):
                findings = review_code("print('hello')")

        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].message, "Avoid print statements.")
        self.assertEqual(findings[0].severity, "low")

    def test_parses_valid_ai_findings(self) -> None:
        result = _parse_findings(
            '{"findings":[{"category":"performance","severity":"medium",'
            '"line":1,"message":"Repeated work","suggestion":"Cache the result"}]}',
            line_count=1,
        )

        self.assertEqual(result[0].category, "performance")
        self.assertEqual(result[0].line, 1)

    def test_rejects_ai_finding_outside_source_lines(self) -> None:
        content = (
            '{"findings":[{"category":"quality","severity":"low","line":2,'
            '"message":"Issue","suggestion":"Fix"}]}'
        )

        with self.assertRaises(AIReviewError):
            _parse_findings(content, line_count=1)

    def test_rejects_ai_finding_with_invalid_category_shape(self) -> None:
        content = (
            '{"findings":[{"category":[],"severity":"low","line":1,'
            '"message":"Issue","suggestion":"Fix"}]}'
        )

        with self.assertRaises(AIReviewError):
            _parse_findings(content, line_count=1)


if __name__ == "__main__":
    unittest.main()
