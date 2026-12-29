import unittest

from backend.app.reviewer import review_code


class LocalReviewerTests(unittest.TestCase):
    def test_detects_python_syntax_error(self) -> None:
        findings = review_code("def broken(:", "example.py")

        self.assertEqual(len(findings), 1)
        self.assertTrue(findings[0].message.startswith("Python syntax error:"))
        self.assertEqual(findings[0].severity, "high")
        self.assertEqual(findings[0].category, "quality")
        self.assertEqual(findings[0].line, 1)

    def test_detects_duplicate_three_line_block(self) -> None:
        code = (
            "def first():\n"
            "    validate(data)\n"
            "    process(data)\n"
            "    save(data)\n"
            "\n"
            "def second():\n"
            "    validate(data)\n"
            "    process(data)\n"
            "    save(data)\n"
        )

        findings = [
            finding for finding in review_code(code, "example.py")
            if "duplicate code block" in finding.message
        ]

        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].line, 7)

    def test_detects_poor_python_names(self) -> None:
        findings = review_code("def BadName():\n    tmp = 1\n", "example.py")
        messages = [finding.message for finding in findings]

        self.assertTrue(any("snake_case" in message for message in messages))
        self.assertTrue(any("Variable name 'tmp'" in message for message in messages))

    def test_detects_todo_and_overlong_line(self) -> None:
        findings = review_code("// TODO: finish\n" + ("x" * 121), "example.js")
        messages = [finding.message for finding in findings]

        self.assertTrue(any("TODO or FIXME" in message for message in messages))
        self.assertTrue(any("120 characters" in message for message in messages))

    def test_does_not_apply_python_ast_checks_to_javascript(self) -> None:
        findings = review_code("const value = 1;", "example.js")

        self.assertEqual(findings, [])


if __name__ == "__main__":
    unittest.main()
